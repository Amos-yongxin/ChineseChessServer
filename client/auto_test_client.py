#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import socket
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_TIMEOUT_MS = 1000
NO_SYNC_TIMEOUT_MS = 250
CONNECT_GAP_MS = 120
GAME_OVER_TIMEOUT_MS = 600
ROLE_PACKET_TYPE = 0xFB
GAME_OVER_PACKET_TYPE = 0xFD
ROLE_STATUS_INVALID = 0xFF
ROLE_STATUS_OCCUPIED = 0xFE
ROLE_STATUS_REPEATED = 0xFD
ROLE_STATUS_LABELS = {
    1: "red",
    2: "black",
    ROLE_STATUS_INVALID: "invalid",
    ROLE_STATUS_OCCUPIED: "occupied",
    ROLE_STATUS_REPEATED: "repeated",
}
TEST_COMMAND_PACKET_TYPE = 0xFC
TEST_COMMAND_LOAD_PRESET = 0x01

INITIAL_STONES: Dict[int, Tuple[str, str, int, int]] = {
    0: ("black", "CHE", 0, 0),
    1: ("black", "MA", 0, 1),
    2: ("black", "XIANG", 0, 2),
    3: ("black", "SHI", 0, 3),
    4: ("black", "JIANG", 0, 4),
    5: ("black", "SHI", 0, 5),
    6: ("black", "XIANG", 0, 6),
    7: ("black", "MA", 0, 7),
    8: ("black", "CHE", 0, 8),
    9: ("black", "PAO", 2, 1),
    10: ("black", "PAO", 2, 7),
    11: ("black", "BING", 3, 0),
    12: ("black", "BING", 3, 2),
    13: ("black", "BING", 3, 4),
    14: ("black", "BING", 3, 6),
    15: ("black", "BING", 3, 8),
    16: ("red", "CHE", 9, 8),
    17: ("red", "MA", 9, 7),
    18: ("red", "XIANG", 9, 6),
    19: ("red", "SHI", 9, 5),
    20: ("red", "JIANG", 9, 4),
    21: ("red", "SHI", 9, 3),
    22: ("red", "XIANG", 9, 2),
    23: ("red", "MA", 9, 1),
    24: ("red", "CHE", 9, 0),
    25: ("red", "PAO", 7, 7),
    26: ("red", "PAO", 7, 1),
    27: ("red", "BING", 6, 8),
    28: ("red", "BING", 6, 6),
    29: ("red", "BING", 6, 4),
    30: ("red", "BING", 6, 2),
    31: ("red", "BING", 6, 0),
}

TEST_PRESETS: Dict[str, Dict[str, object]] = {
    "perpetual_check_loop": {
        "id": 1,
        "live_positions": {
            4: (0, 3),
            20: (9, 5),
            24: (2, 4),
        },
    },
    "stalemate_trap": {
        "id": 2,
        "live_positions": {
            4: (0, 4),
            3: (1, 4),
            16: (1, 3),
            24: (2, 5),
            20: (9, 4),
        },
    },
    "insufficient_material": {
        "id": 3,
        "live_positions": {
            4: (0, 4),
            20: (9, 3),
        },
    },
    "low_material_knights": {
        "id": 4,
        "live_positions": {
            4: (0, 3),
            20: (9, 5),
            7: (2, 8),
            23: (7, 0),
        },
    },
}

GAME_OVER_LABELS = {
    1: "red_win",
    2: "black_win",
    3: "draw",
}

GAME_OVER_REASON_LABELS = {
    1: "checkmate",
    2: "stalemate",
    3: "perpetual_check",
    4: "perpetual_chase",
    5: "repetition",
    6: "timeout",
    7: "violation_limit",
    8: "game_duration_limit",
    9: "max_moves",
    10: "insufficient_material",
    11: "no_capture_limit",
    12: "low_material_no_progress",
    13: "disconnect",
}


@dataclass
class Step:
    name: str
    actor: str
    kind: str = "move"
    payload: Optional[Tuple[int, int, int]] = None
    preset_name: Optional[str] = None
    raw: Optional[bytes] = None
    chunks: List[bytes] = field(default_factory=list)
    delays_ms: List[int] = field(default_factory=list)
    expected_ack: Optional[int] = None
    expected_sync: Optional[Tuple[int, int, int]] = None
    expected_game_over: Optional[str] = None
    expected_game_over_reason: Optional[str] = None
    expect_no_sync: bool = False
    expected_violations: Optional[Dict[str, int]] = None
    exploratory: bool = False
    note: str = ""
    ack_timeout_ms: Optional[int] = None
    sync_timeout_ms: Optional[int] = None
    game_over_timeout_ms: int = GAME_OVER_TIMEOUT_MS
    no_sync_timeout_ms: int = NO_SYNC_TIMEOUT_MS
    wait_ms: int = 0
    count_violation: bool = True


@dataclass
class Suite:
    name: str
    description: str
    steps: List[Step]
    exploratory: bool = False
    manual_notes: List[str] = field(default_factory=list)


class BoardState:
    def __init__(self) -> None:
        self.positions: Dict[int, Tuple[int, int]] = {}
        self.dead: Dict[int, bool] = {}
        self.load_initial()

    def load_initial(self) -> None:
        live_positions = {stone_id: (row, col) for stone_id, (_color, _piece, row, col) in INITIAL_STONES.items()}
        self.load_layout(live_positions)

    def load_layout(self, live_positions: Dict[int, Tuple[int, int]]) -> None:
        self.positions.clear()
        self.dead.clear()
        for stone_id, (_color, _piece, row, col) in INITIAL_STONES.items():
            self.positions[stone_id] = live_positions.get(stone_id, (row, col))
            self.dead[stone_id] = stone_id not in live_positions

    def piece_at(self, row: int, col: int) -> Optional[int]:
        for stone_id, pos in self.positions.items():
            if not self.dead[stone_id] and pos == (row, col):
                return stone_id
        return None

    def apply_move(self, stone_id: int, row: int, col: int) -> Optional[int]:
        killed = self.piece_at(row, col)
        if killed is not None and killed != stone_id:
            self.dead[killed] = True
        self.positions[stone_id] = (row, col)
        return killed


class ProtocolClient:
    def __init__(self, name: str, host: str, port: int, timeout_ms: int) -> None:
        self.name = name
        self.host = host
        self.port = port
        self.timeout_ms = timeout_ms
        self.sock: Optional[socket.socket] = None

    def connect(self) -> None:
        self.sock = socket.create_connection((self.host, self.port), timeout=self.timeout_ms / 1000.0)
        self.sock.settimeout(self.timeout_ms / 1000.0)

    def declare_role(self) -> None:
        role_code = 1 if self.name == "red" else 2
        self.send_raw(bytes([ROLE_PACKET_TYPE, role_code]))

    def receive_role_status(self) -> int:
        raw = self.recv_exact(2, timeout_ms=self.timeout_ms)
        if len(raw) != 2 or raw[0] != ROLE_PACKET_TYPE:
            raise ValueError(f"{self.name} unexpected role handshake payload: {list(raw)}")
        return raw[1]

    def wait_disconnected(self, timeout_ms: int) -> bool:
        if self.sock is None:
            return True
        deadline = time.monotonic() + (timeout_ms / 1000.0)
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self.sock.settimeout(remaining)
                try:
                    chunk = self.sock.recv(1)
                except socket.timeout:
                    return False
                except (ConnectionError, OSError):
                    return True
                if not chunk:
                    return True
                return False
        finally:
            if self.sock is not None:
                self.sock.settimeout(self.timeout_ms / 1000.0)

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            finally:
                self.sock = None

    def send_move(self, payload: Tuple[int, int, int]) -> None:
        data = bytes(self._to_byte(v) for v in payload)
        self.send_raw(data)

    def send_raw(self, data: bytes) -> None:
        if self.sock is None:
            raise RuntimeError(f"{self.name} not connected")
        self.sock.sendall(data)

    def send_chunks(self, chunks: List[bytes], delays_ms: List[int]) -> None:
        if self.sock is None:
            raise RuntimeError(f"{self.name} not connected")
        for index, chunk in enumerate(chunks):
            self.sock.sendall(chunk)
            if index < len(delays_ms):
                time.sleep(delays_ms[index] / 1000.0)

    def recv_exact(self, size: int, timeout_ms: Optional[int] = None) -> bytes:
        if self.sock is None:
            raise RuntimeError(f"{self.name} not connected")
        deadline = time.monotonic() + ((timeout_ms or self.timeout_ms) / 1000.0)
        data = bytearray()
        while len(data) < size:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"{self.name} recv_exact timeout waiting for {size} bytes")
            self.sock.settimeout(remaining)
            try:
                chunk = self.sock.recv(size - len(data))
            except socket.timeout as exc:
                raise TimeoutError(f"{self.name} recv_exact timeout waiting for {size} bytes") from exc
            if not chunk:
                raise ConnectionError(f"{self.name} disconnected while waiting for {size} bytes")
            data.extend(chunk)
        self.sock.settimeout(self.timeout_ms / 1000.0)
        return bytes(data)

    def recv_optional_exact(self, size: int, timeout_ms: int) -> Optional[bytes]:
        try:
            return self.recv_exact(size, timeout_ms=timeout_ms)
        except TimeoutError:
            return None

    def recv_game_over_after_type(self, timeout_ms: int) -> Tuple[str, str]:
        tail = self.recv_exact(2, timeout_ms=timeout_ms)
        return self.decode_game_over(bytes([GAME_OVER_PACKET_TYPE]) + tail, self.name)

    def recv_optional_game_over(self, timeout_ms: int) -> Optional[Tuple[str, str]]:
        raw = self.recv_optional_exact(3, timeout_ms=timeout_ms)
        if raw is None:
            return None
        return self.decode_game_over(raw, self.name)

    @staticmethod
    def decode_game_over(raw: bytes, client_name: str = "client") -> Tuple[str, str]:
        if len(raw) != 3 or raw[0] != GAME_OVER_PACKET_TYPE:
            raise ValueError(f"{client_name} unexpected game-over payload: {list(raw)}")
        return (
            GAME_OVER_LABELS.get(raw[1], f"unknown:{raw[1]}"),
            GAME_OVER_REASON_LABELS.get(raw[2], f"unknown:{raw[2]}"),
        )

    def drain_available(self, timeout_ms: int) -> bytes:
        if self.sock is None:
            raise RuntimeError(f"{self.name} not connected")
        deadline = time.monotonic() + (timeout_ms / 1000.0)
        collected = bytearray()
        self.sock.settimeout(max(0.05, timeout_ms / 1000.0))
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            self.sock.settimeout(remaining)
            try:
                chunk = self.sock.recv(64)
            except socket.timeout:
                break
            if not chunk:
                break
            collected.extend(chunk)
        self.sock.settimeout(self.timeout_ms / 1000.0)
        return bytes(collected)

    @staticmethod
    def _to_byte(value: int) -> int:
        if not 0 <= value <= 255:
            raise ValueError(f"byte value out of range: {value}")
        return value


class SuiteRunner:
    def __init__(self, host: str, port: int, timeout_ms: int, strict_exploratory: bool) -> None:
        self.host = host
        self.port = port
        self.timeout_ms = timeout_ms
        self.strict_exploratory = strict_exploratory

    def run_suite(self, suite: Suite) -> Tuple[bool, List[dict]]:
        print(f"=== Running suite: {suite.name} ===")
        print(suite.description)
        for note in suite.manual_notes:
            print(f"[NOTE] {note}")

        if suite.name == "handshake_security":
            return self._run_handshake_security_suite(suite)

        red = ProtocolClient("red", self.host, self.port, self.timeout_ms)
        black = ProtocolClient("black", self.host, self.port, self.timeout_ms)
        board = BoardState()
        violations = {"red": 0, "black": 0}
        results: List[dict] = []
        ok = True

        try:
            red.connect()
            time.sleep(CONNECT_GAP_MS / 1000.0)
            black.connect()
            red.declare_role()
            black.declare_role()

            red_status = red.receive_role_status()
            black_status = black.receive_role_status()
            if red_status != 1 or black_status != 2:
                raise RuntimeError(
                    f"role handshake failed: red_status={red_status}, black_status={black_status}"
                )

            for step in suite.steps:
                result = self._run_step(suite, step, red, black, board, violations)
                results.append(result)
                self._print_step_result(step, result)
                if result["status"] == "FAIL":
                    ok = False
                    break
        finally:
            red.close()
            black.close()

        summary = f"Suite {suite.name}: {'PASS' if ok else 'FAIL'}"
        print(summary)
        return ok, results

    def _run_handshake_security_suite(self, suite: Suite) -> Tuple[bool, List[dict]]:
        results: List[dict] = []
        ok = True

        def record(
            step: str,
            actor: str,
            kind: str,
            payload: Any,
            status: str,
            note: str = "",
            role_status: Optional[Any] = None,
            ack: Optional[int] = None,
            sync: Optional[Tuple[int, int, int]] = None,
            game_over: Optional[str] = None,
            game_over_reason: Optional[str] = None,
        ) -> None:
            result = {
                "suite": suite.name,
                "step": step,
                "actor": actor,
                "kind": kind,
                "payload": payload,
                "role_status": role_status,
                "ack": ack,
                "sync": list(sync) if sync is not None else None,
                "game_over": game_over,
                "game_over_reason": game_over_reason,
                "violations": {"red": 0, "black": 0},
                "status": status,
                "note": note,
            }
            results.append(result)
            self._print_handshake_result(result)

        def role_status_text(status: Optional[int]) -> str:
            if status is None:
                return "None"
            return ROLE_STATUS_LABELS.get(status, f"unknown:{status}")

        def run_rejected_handshake_case(step: str, actor: str, payloads: List[bytes], expected_status: int) -> bool:
            client = ProtocolClient(actor, self.host, self.port, self.timeout_ms)
            status = "PASS"
            note = ""
            role_status: Optional[int] = None
            disconnected = False
            try:
                client.connect()
                for payload in payloads:
                    client.send_raw(payload)
                role_status = client.receive_role_status()
                if role_status != expected_status:
                    status = "FAIL"
                    note = f"expected_role_status={role_status_text(expected_status)}, actual={role_status_text(role_status)}"
                else:
                    disconnected = client.wait_disconnected(self.timeout_ms)
                    if not disconnected:
                        status = "FAIL"
                        note = "server did not disconnect rejected client"
            except Exception as exc:  # noqa: BLE001
                status = "FAIL"
                note = f"exception={exc}"
            finally:
                client.close()
                time.sleep(CONNECT_GAP_MS / 1000.0)

            payload_repr = [list(payload) for payload in payloads]
            if role_status is not None and not note:
                note = f"role_status={role_status_text(role_status)}, disconnected={disconnected}"
            record(step, actor, "handshake", payload_repr, status, note, role_status)
            return status == "PASS"

        def run_accepted_move(step: str, actor: ProtocolClient, peer: ProtocolClient, payload: Tuple[int, int, int]) -> bool:
            status = "PASS"
            note = ""
            ack_value: Optional[int] = None
            sync_value: Optional[Tuple[int, int, int]] = None
            try:
                actor.send_move(payload)
                ack_raw = actor.recv_exact(1, timeout_ms=self.timeout_ms)
                ack_value = int.from_bytes(ack_raw, byteorder="little", signed=True)
                if ack_value != 1:
                    status = "FAIL"
                    note = f"expected_ack=1, actual={ack_value}"
                else:
                    sync_raw = peer.recv_exact(3, timeout_ms=self.timeout_ms)
                    sync_value = tuple(sync_raw[i] for i in range(3))
                    if sync_value != payload:
                        status = "FAIL"
                        note = f"expected_sync={payload}, actual={sync_value}"
            except Exception as exc:  # noqa: BLE001
                status = "FAIL"
                note = f"exception={exc}"
            record(step, actor.name, "move", list(payload), status, note, ack=ack_value, sync=sync_value)
            return status == "PASS"

        ok = run_rejected_handshake_case(
            "first packet move rejected",
            "rogue_move",
            [bytes([29, 5, 4])],
            ROLE_STATUS_INVALID,
        ) and ok
        ok = run_rejected_handshake_case(
            "invalid role rejected",
            "bad_role",
            [bytes([ROLE_PACKET_TYPE, 3])],
            ROLE_STATUS_INVALID,
        ) and ok
        ok = run_rejected_handshake_case(
            "repeated role before ready rejected",
            "repeat_before_ready",
            [bytes([ROLE_PACKET_TYPE, 1]), bytes([ROLE_PACKET_TYPE, 1])],
            ROLE_STATUS_REPEATED,
        ) and ok

        red = ProtocolClient("red", self.host, self.port, self.timeout_ms)
        black = ProtocolClient("black", self.host, self.port, self.timeout_ms)
        intruder = ProtocolClient("red_intruder", self.host, self.port, self.timeout_ms)
        active_game_ready = False
        try:
            role_statuses: Dict[str, int] = {}
            status = "PASS"
            note = ""
            try:
                red.connect()
                red.send_raw(bytes([ROLE_PACKET_TYPE, 1]))
                time.sleep(CONNECT_GAP_MS / 1000.0)

                intruder.connect()
                intruder.send_raw(bytes([ROLE_PACKET_TYPE, 1]))
                intruder_status = intruder.receive_role_status()
                role_statuses["red_intruder"] = intruder_status
                if intruder_status != ROLE_STATUS_OCCUPIED:
                    status = "FAIL"
                    note = f"expected_intruder_status=occupied, actual={role_status_text(intruder_status)}"
                elif not intruder.wait_disconnected(self.timeout_ms):
                    status = "FAIL"
                    note = "server did not disconnect occupied red intruder"
                intruder.close()
                time.sleep(CONNECT_GAP_MS / 1000.0)

                if status == "PASS":
                    black.connect()
                    black.send_raw(bytes([ROLE_PACKET_TYPE, 2]))
                    red_status = red.receive_role_status()
                    black_status = black.receive_role_status()
                    role_statuses["red"] = red_status
                    role_statuses["black"] = black_status
                    if red_status != 1 or black_status != 2:
                        status = "FAIL"
                        note = f"expected_red_black_status=(red, black), actual=({role_status_text(red_status)}, {role_status_text(black_status)})"
                    else:
                        active_game_ready = True
                        note = "occupied intruder rejected; legal red/black handshake succeeded"
            except Exception as exc:  # noqa: BLE001
                status = "FAIL"
                note = f"exception={exc}"
            record(
                "occupied red does not poison legal handshake",
                "red_intruder",
                "handshake",
                [[ROLE_PACKET_TYPE, 1], [ROLE_PACKET_TYPE, 1], [ROLE_PACKET_TYPE, 2]],
                status,
                note,
                role_statuses,
            )
            ok = (status == "PASS") and ok

            if active_game_ready:
                ok = run_accepted_move("red legal pawn after handshake attacks", red, black, (29, 5, 4)) and ok
                ok = run_accepted_move("black legal pawn after handshake attacks", black, red, (13, 4, 4)) and ok

                status = "PASS"
                note = ""
                role_status: Optional[int] = None
                game_over: Optional[str] = None
                game_over_reason: Optional[str] = None
                try:
                    red.send_raw(bytes([ROLE_PACKET_TYPE, 1]))
                    role_status = red.receive_role_status()
                    if role_status != ROLE_STATUS_REPEATED:
                        status = "FAIL"
                        note = f"expected_role_status=repeated, actual={role_status_text(role_status)}"
                    elif not red.wait_disconnected(self.timeout_ms):
                        status = "FAIL"
                        note = "server did not disconnect repeated-role client after game ready"
                    else:
                        peer_game_over = black.recv_optional_game_over(self.timeout_ms)
                        if peer_game_over != ("black_win", "disconnect"):
                            status = "FAIL"
                            note = f"expected_black_game_over=('black_win', 'disconnect'), actual={peer_game_over}"
                        else:
                            game_over, game_over_reason = peer_game_over
                            note = "repeated role rejected; peer received disconnect game over"
                except Exception as exc:  # noqa: BLE001
                    status = "FAIL"
                    note = f"exception={exc}"
                record(
                    "repeated role after game ready rejected",
                    "red",
                    "handshake",
                    [ROLE_PACKET_TYPE, 1],
                    status,
                    note,
                    role_status,
                    game_over=game_over,
                    game_over_reason=game_over_reason,
                )
                ok = (status == "PASS") and ok
        finally:
            red.close()
            black.close()
            intruder.close()

        summary = f"Suite {suite.name}: {'PASS' if ok else 'FAIL'}"
        print(summary)
        return ok, results

    def _run_step(
        self,
        suite: Suite,
        step: Step,
        red: ProtocolClient,
        black: ProtocolClient,
        board: BoardState,
        violations: Dict[str, int],
    ) -> dict:
        actor = red if step.actor == "red" else black
        peer = black if step.actor == "red" else red
        payload_repr = None
        ack_value: Optional[int] = None
        sync_value: Optional[Tuple[int, int, int]] = None
        game_over: Optional[str] = None
        game_over_reason: Optional[str] = None
        note = step.note
        status = "PASS"

        try:
            if step.note:
                print(f"[STEP NOTE] {step.note}")

            if step.kind == "move":
                if step.payload is None:
                    raise ValueError(f"step {step.name} missing payload")
                payload_repr = list(step.payload)
                actor.send_move(step.payload)
                status, ack_value, sync_value, game_over, game_over_reason, note = self._handle_move_step(
                    step, actor, peer, board, violations, note
                )
            elif step.kind == "preset":
                if not step.preset_name:
                    raise ValueError(f"step {step.name} missing preset name")
                payload_repr = [TEST_COMMAND_PACKET_TYPE, TEST_COMMAND_LOAD_PRESET, TEST_PRESETS[step.preset_name]["id"]]
                status, ack_value, note = self._handle_preset_step(step, actor, board, violations, note)
            elif step.kind == "sleep":
                payload_repr = ["sleep", step.wait_ms]
                time.sleep(step.wait_ms / 1000.0)
                note = self._merge_note(note, f"wait_ms={step.wait_ms}")
            elif step.kind == "wait_game_over":
                status, game_over, game_over_reason, note = self._handle_wait_game_over_step(step, actor, peer, note)
            elif step.kind == "raw":
                raw = step.raw or b""
                payload_repr = list(raw)
                actor.send_raw(raw)
                status, ack_value, sync_value, game_over, game_over_reason, note = self._handle_exploratory_step(step, actor, peer, note)
            elif step.kind == "partial":
                payload_repr = [list(chunk) for chunk in step.chunks]
                actor.send_chunks(step.chunks, step.delays_ms)
                status, ack_value, sync_value, game_over, game_over_reason, note = self._handle_exploratory_step(step, actor, peer, note)
            else:
                raise ValueError(f"unknown step kind: {step.kind}")
        except Exception as exc:  # noqa: BLE001
            note = f"{note} | exception={exc}".strip(" |")
            if step.exploratory or suite.exploratory:
                status = "FAIL" if self.strict_exploratory else "OBSERVE"
            else:
                status = "FAIL"

        if step.expected_violations is not None and status == "PASS":
            if violations != step.expected_violations:
                status = "FAIL"
                note = self._merge_note(note, f"expected_violations={step.expected_violations}, actual={violations}")

        return {
            "suite": suite.name,
            "step": step.name,
            "actor": step.actor,
            "kind": step.kind,
            "payload": payload_repr,
            "ack": ack_value,
            "sync": list(sync_value) if sync_value is not None else None,
            "game_over": game_over,
            "game_over_reason": game_over_reason,
            "violations": dict(violations),
            "status": status,
            "note": note,
        }

    def _handle_move_step(
        self,
        step: Step,
        actor: ProtocolClient,
        peer: ProtocolClient,
        board: BoardState,
        violations: Dict[str, int],
        note: str,
    ) -> Tuple[str, Optional[int], Optional[Tuple[int, int, int]], Optional[str], Optional[str], str]:
        ack_timeout = step.ack_timeout_ms or self.timeout_ms
        ack_raw = actor.recv_exact(1, timeout_ms=ack_timeout)
        if ack_raw[0] == GAME_OVER_PACKET_TYPE:
            game_over, game_over_reason = actor.recv_game_over_after_type(timeout_ms=ack_timeout)
            peer_packet = peer.recv_optional_game_over(step.game_over_timeout_ms)
            if peer_packet and peer_packet != (game_over, game_over_reason):
                return "FAIL", None, None, game_over, game_over_reason, self._merge_note(
                    note,
                    f"actor_game_over={(game_over, game_over_reason)}, peer_game_over={peer_packet}",
                )
            if (step.expected_game_over or step.expected_game_over_reason) and peer_packet is None:
                return "FAIL", None, None, game_over, game_over_reason, self._merge_note(note, "peer_game_over_packet_missing")
            if step.expected_ack is not None:
                return "FAIL", None, None, game_over, game_over_reason, self._merge_note(
                    note,
                    f"expected_ack={step.expected_ack}, actual_game_over={(game_over, game_over_reason)}",
                )
            status, note = self._check_expected_game_over(step, game_over, game_over_reason, note)
            return status, None, None, game_over, game_over_reason, note

        ack_value = int.from_bytes(ack_raw, byteorder="little", signed=True)
        if step.expected_ack is not None and ack_value != step.expected_ack:
            return "FAIL", ack_value, None, None, None, self._merge_note(note, f"expected_ack={step.expected_ack}, actual={ack_value}")

        if ack_value == 1:
            sync_raw = peer.recv_exact(3, timeout_ms=step.sync_timeout_ms or self.timeout_ms)
            sync_value = tuple(sync_raw[i] for i in range(3))
            expected_sync = step.expected_sync or step.payload
            if expected_sync is not None and sync_value != expected_sync:
                return "FAIL", ack_value, sync_value, None, None, self._merge_note(note, f"expected_sync={expected_sync}, actual={sync_value}")
            board.apply_move(*sync_value)
            game_over, game_over_reason, note = self._check_game_over(step, actor, peer, note)
            status, note = self._check_expected_game_over(step, game_over, game_over_reason, note)
            if status == "FAIL":
                return "FAIL", ack_value, sync_value, game_over, game_over_reason, note
            return "PASS", ack_value, sync_value, game_over, game_over_reason, note

        if ack_value == -1:
            if step.count_violation:
                violations[step.actor] += 1
            peer_game_over: Optional[Tuple[str, str]] = None
            if step.expect_no_sync:
                unexpected_sync = peer.recv_optional_exact(3, timeout_ms=step.no_sync_timeout_ms)
                if unexpected_sync is not None:
                    if unexpected_sync[0] == GAME_OVER_PACKET_TYPE:
                        peer_game_over = ProtocolClient.decode_game_over(unexpected_sync, peer.name)
                    else:
                        sync_value = tuple(unexpected_sync[i] for i in range(3))
                        return "FAIL", ack_value, sync_value, None, None, self._merge_note(note, f"unexpected_sync={sync_value}")
            if peer_game_over is not None:
                actor_game_over = actor.recv_optional_game_over(step.game_over_timeout_ms)
                if actor_game_over != peer_game_over:
                    return "FAIL", ack_value, None, peer_game_over[0], peer_game_over[1], self._merge_note(
                        note,
                        f"actor_game_over={actor_game_over}, peer_game_over={peer_game_over}",
                    )
                game_over, game_over_reason = peer_game_over
            else:
                game_over, game_over_reason, note = self._check_game_over(step, actor, peer, note)
            status, note = self._check_expected_game_over(step, game_over, game_over_reason, note)
            if status == "FAIL":
                return "FAIL", ack_value, None, game_over, game_over_reason, note
            return "PASS", ack_value, None, game_over, game_over_reason, note

        return "FAIL", ack_value, None, None, None, self._merge_note(note, "unexpected_ack_value")

    def _handle_preset_step(
        self,
        step: Step,
        actor: ProtocolClient,
        board: BoardState,
        violations: Dict[str, int],
        note: str,
    ) -> Tuple[str, Optional[int], str]:
        preset = TEST_PRESETS[step.preset_name]
        payload = bytes([TEST_COMMAND_PACKET_TYPE, TEST_COMMAND_LOAD_PRESET, int(preset["id"])])
        actor.send_raw(payload)
        ack_raw = actor.recv_exact(1, timeout_ms=step.ack_timeout_ms or self.timeout_ms)
        ack_value = int.from_bytes(ack_raw, byteorder="little", signed=True)
        if ack_value != 1:
            return "FAIL", ack_value, self._merge_note(note, f"preset_ack_failed={ack_value}")
        board.load_layout(dict(preset["live_positions"]))
        violations["red"] = 0
        violations["black"] = 0
        return "PASS", ack_value, self._merge_note(note, f"preset={step.preset_name}")

    def _handle_exploratory_step(
        self,
        step: Step,
        actor: ProtocolClient,
        peer: ProtocolClient,
        note: str,
    ) -> Tuple[str, Optional[int], Optional[Tuple[int, int, int]], Optional[str], Optional[str], str]:
        actor_bytes = actor.drain_available(step.ack_timeout_ms or 600)
        peer_bytes = peer.drain_available(step.sync_timeout_ms or 600)
        ack_value = None
        sync_value = None
        game_over = None
        game_over_reason = None
        if len(actor_bytes) >= 1:
            ack_value = int.from_bytes(actor_bytes[:1], byteorder="little", signed=True)
        if len(peer_bytes) >= 3:
            sync_value = tuple(peer_bytes[:3][i] for i in range(3))
        for data in (actor_bytes, peer_bytes):
            for index in range(max(0, len(data) - 2)):
                if data[index] == GAME_OVER_PACKET_TYPE:
                    game_over = GAME_OVER_LABELS.get(data[index + 1], f"unknown:{data[index + 1]}")
                    game_over_reason = GAME_OVER_REASON_LABELS.get(data[index + 2], f"unknown:{data[index + 2]}")
                    break
            if game_over:
                break
        note = self._merge_note(
            note,
            f"actor_bytes={list(actor_bytes) if actor_bytes else []}, peer_bytes={list(peer_bytes) if peer_bytes else []}",
        )
        return ("OBSERVE" if not self.strict_exploratory else "PASS"), ack_value, sync_value, game_over, game_over_reason, note

    def _handle_wait_game_over_step(
        self,
        step: Step,
        actor: ProtocolClient,
        peer: ProtocolClient,
        note: str,
    ) -> Tuple[str, Optional[str], Optional[str], str]:
        game_over, game_over_reason, note = self._check_game_over(step, actor, peer, note)
        status, note = self._check_expected_game_over(step, game_over, game_over_reason, note)
        return status, game_over, game_over_reason, note

    def _check_game_over(
        self,
        step: Step,
        actor: ProtocolClient,
        peer: ProtocolClient,
        note: str,
    ) -> Tuple[Optional[str], Optional[str], str]:
        has_expected_game_over = step.expected_game_over or step.expected_game_over_reason
        timeout_ms = step.game_over_timeout_ms if has_expected_game_over else min(120, step.game_over_timeout_ms)
        actor_packet = actor.recv_optional_game_over(timeout_ms)
        peer_packet = peer.recv_optional_game_over(timeout_ms)

        if actor_packet and peer_packet and actor_packet != peer_packet:
            note = self._merge_note(note, f"actor_game_over={actor_packet}, peer_game_over={peer_packet}")
            return None, None, note
        if has_expected_game_over and (actor_packet is None or peer_packet is None):
            note = self._merge_note(
                note,
                f"game_over_packet_missing actor={actor_packet is None} peer={peer_packet is None}",
            )
            return None, None, note
        packet = actor_packet or peer_packet
        if packet is None:
            return None, None, note
        return packet[0], packet[1], note

    def _check_expected_game_over(
        self,
        step: Step,
        game_over: Optional[str],
        game_over_reason: Optional[str],
        note: str,
    ) -> Tuple[str, str]:
        if not step.expected_game_over and not step.expected_game_over_reason and game_over is not None:
            return "FAIL", self._merge_note(note, f"unexpected_game_over={game_over}, reason={game_over_reason}")
        if step.expected_game_over and game_over != step.expected_game_over:
            return "FAIL", self._merge_note(note, f"expected_game_over={step.expected_game_over}, actual={game_over}")
        if step.expected_game_over_reason and game_over_reason != step.expected_game_over_reason:
            return "FAIL", self._merge_note(
                note,
                f"expected_game_over_reason={step.expected_game_over_reason}, actual={game_over_reason}",
            )
        return "PASS", note

    @staticmethod
    def _merge_note(base: str, extra: str) -> str:
        if not base:
            return extra
        if not extra:
            return base
        return f"{base} | {extra}"

    @staticmethod
    def _print_step_result(step: Step, result: dict) -> None:
        violations = result["violations"]
        print(
            f"[{result['status']}] {step.name} actor={step.actor} payload={result['payload']} "
            f"ack={result['ack']} sync={result['sync']} game_over={result['game_over']} "
            f"reason={result['game_over_reason']} "
            f"violations=red:{violations['red']}/3 black:{violations['black']}/3"
        )
        if result["note"]:
            print(f"        note: {result['note']}")

    @staticmethod
    def _print_handshake_result(result: dict) -> None:
        print(
            f"[{result['status']}] {result['step']} actor={result['actor']} payload={result['payload']} "
            f"role_status={result['role_status']} ack={result['ack']} sync={result['sync']} "
            f"game_over={result['game_over']} reason={result['game_over_reason']}"
        )
        if result["note"]:
            print(f"        note: {result['note']}")


def move_step(
    name: str,
    actor: str,
    payload: Tuple[int, int, int],
    expected_ack: int,
    expected_violations: Optional[Dict[str, int]] = None,
    expected_game_over: Optional[str] = None,
    expected_game_over_reason: Optional[str] = None,
    note: str = "",
    ack_timeout_ms: Optional[int] = None,
    count_violation: Optional[bool] = None,
) -> Step:
    return Step(
        name=name,
        actor=actor,
        kind="move",
        payload=payload,
        expected_ack=expected_ack,
        expected_sync=payload if expected_ack == 1 else None,
        expected_game_over=expected_game_over,
        expected_game_over_reason=expected_game_over_reason,
        expect_no_sync=expected_ack == -1,
        expected_violations=expected_violations,
        note=note,
        ack_timeout_ms=ack_timeout_ms,
        count_violation=(expected_ack == -1) if count_violation is None else count_violation,
    )


def preset_step(name: str, actor: str, preset_name: str, note: str = "") -> Step:
    return Step(
        name=name,
        actor=actor,
        kind="preset",
        preset_name=preset_name,
        note=note,
    )


def sleep_step(name: str, wait_ms: int, actor: str = "red", note: str = "") -> Step:
    return Step(
        name=name,
        actor=actor,
        kind="sleep",
        wait_ms=wait_ms,
        note=note,
    )


def wait_game_over_step(
    name: str,
    actor: str,
    expected_game_over: str,
    expected_game_over_reason: str,
    timeout_ms: int,
    note: str = "",
) -> Step:
    return Step(
        name=name,
        actor=actor,
        kind="wait_game_over",
        expected_game_over=expected_game_over,
        expected_game_over_reason=expected_game_over_reason,
        game_over_timeout_ms=timeout_ms,
        note=note,
    )


def build_suites() -> Dict[str, Suite]:
    suites = {
        "smoke": Suite(
            name="smoke",
            description="验证双连接、显式角色握手、合法 ACK、合法同步和基本回合切换。",
            steps=[
                move_step("red pawn forward", "red", (29, 5, 4), 1),
                move_step("black pawn forward", "black", (13, 4, 4), 1),
            ],
        ),
        "security_compat": Suite(
            name="security_compat",
            description="验证正式服务端拒绝测试命令、畸形字段、越权操控和规则作弊，且旧客户端合法走子流程不受影响。",
            steps=[
                move_step(
                    "red test preset command rejected",
                    "red",
                    (TEST_COMMAND_PACKET_TYPE, TEST_COMMAND_LOAD_PRESET, 1),
                    -1,
                    {"red": 0, "black": 0},
                    note="客户端不得通过 0xFC 测试命令修改服务端局面。",
                    count_violation=False,
                ),
                move_step(
                    "red unknown test command rejected",
                    "red",
                    (TEST_COMMAND_PACKET_TYPE, 0xFF, 0xFF),
                    -1,
                    {"red": 0, "black": 0},
                    note="0xFC 变体命令也应被拒绝，避免客户端探测调试后门。",
                    count_violation=False,
                ),
                move_step(
                    "red operates black piece rejected",
                    "red",
                    (13, 4, 4),
                    -1,
                    {"red": 1, "black": 0},
                    note="红方不能伪造请求移动黑方棋子。",
                ),
                move_step("red legal pawn still works", "red", (29, 5, 4), 1, {"red": 1, "black": 0}),
                move_step(
                    "black out-of-range id rejected",
                    "black",
                    (32, 4, 4),
                    -1,
                    {"red": 1, "black": 0},
                    note="畸形棋子 id 应被拒绝，且不应同步给对手。",
                    count_violation=False,
                ),
                move_step(
                    "black out-of-range row rejected",
                    "black",
                    (13, 10, 4),
                    -1,
                    {"red": 1, "black": 0},
                    note="畸形 row 应被拒绝，且不应同步给对手。",
                    count_violation=False,
                ),
                move_step(
                    "black out-of-range col rejected",
                    "black",
                    (13, 4, 9),
                    -1,
                    {"red": 1, "black": 0},
                    note="畸形 col 应被拒绝，且不应同步给对手。",
                    count_violation=False,
                ),
                move_step(
                    "black operates red piece rejected",
                    "black",
                    (29, 4, 4),
                    -1,
                    {"red": 1, "black": 1},
                    note="黑方不能伪造请求移动红方棋子。",
                ),
                move_step("black legal pawn still works", "black", (13, 4, 4), 1, {"red": 1, "black": 1}),
                move_step(
                    "red blocked rook rejected",
                    "red",
                    (24, 5, 0),
                    -1,
                    {"red": 2, "black": 1},
                    note="棋规作弊应由服务端裁判拒绝，棋盘状态不能被污染。",
                ),
                move_step("red legal side pawn still works", "red", (31, 5, 0), 1, {"red": 2, "black": 1}),
            ],
        ),
        "handshake_security": Suite(
            name="handshake_security",
            description="验证握手前走子、非法角色、重复声明和角色抢占均被拒绝，且合法客户端仍可正常入局。",
            steps=[],
            manual_notes=[
                "本套件会创建多个短连接；运行前请确保服务端处于空局监听状态，运行后请重新打开下一局监听。",
            ],
        ),
        "quick_turn_timer": Suite(
            name="quick_turn_timer",
            description="验证黑方抢先出子不计犯规，也不污染后续红黑双方单步计时。",
            manual_notes=["建议 Game/move_timeout_sec 不小于 5；当前默认配置为 8 秒。"],
            steps=[
                move_step(
                    "black moves before red turn",
                    "black",
                    (13, 4, 4),
                    -1,
                    {"red": 0, "black": 0},
                    note="黑方抢先出子应只被拒绝，不计犯规。",
                    count_violation=False,
                ),
                sleep_step("red still has remaining time", 3500, note="红方等待后再走，验证抢跑包没有吃掉红方整步时间。"),
                move_step("red pawn forward after black early move", "red", (29, 5, 4), 1, {"red": 0, "black": 0}),
                sleep_step("black gets its own turn time", 3500, actor="black", note="黑方等待后再走，验证红方合法走子后黑方获得独立计时。"),
                move_step("black pawn forward after timer reset", "black", (13, 4, 4), 1, {"red": 0, "black": 0}),
            ],
        ),
        "invalid_then_timeout": Suite(
            name="invalid_then_timeout",
            description="验证红方犯规后仍由红方行动，且不行动会继续计时并超时判负。",
            manual_notes=["按当前默认 Game/move_timeout_sec=8 验证；若配置更大，请相应调大本套件等待时间。"],
            steps=[
                move_step("red invalid horse-leg move", "red", (23, 8, 3), -1, {"red": 1, "black": 0}),
                wait_game_over_step(
                    "red times out after violation",
                    "red",
                    "black_win",
                    "timeout",
                    12000,
                    note="红方犯规后不再行动，服务端应保持红方计时并最终超时。",
                ),
            ],
        ),
        "max_half_moves": Suite(
            name="max_half_moves",
            description="验证达到最大步数后由服务端判和。",
            manual_notes=["运行前请将 config.ini 的 Game/max_half_moves 设置为 2。"],
            steps=[
                move_step("red pawn forward", "red", (29, 5, 4), 1),
                move_step(
                    "black pawn reaches move limit",
                    "black",
                    (13, 4, 4),
                    1,
                    expected_game_over="draw",
                    expected_game_over_reason="max_moves",
                ),
            ],
        ),
        "max_half_moves_piece_advantage_red": Suite(
            name="max_half_moves_piece_advantage_red",
            description="验证最大步数原本触发和棋时，红方存活子数更多则改判红方胜利。",
            manual_notes=["运行前请将 config.ini 的 Game/max_half_moves 设置为 2。"],
            steps=[
                move_step("red cannon captures black horse", "red", (26, 0, 1), 1),
                move_step(
                    "black pawn reaches move limit",
                    "black",
                    (13, 4, 4),
                    1,
                    expected_game_over="red_win",
                    expected_game_over_reason="max_moves",
                ),
            ],
        ),
        "insufficient_material_draw": Suite(
            name="insufficient_material_draw",
            description="验证双方无车马炮兵卒时由服务端判和。",
            manual_notes=["运行前请将 config.ini 的 Game/insufficient_material_draw 设置为 true。"],
            steps=[
                preset_step("load insufficient material preset", "red", "insufficient_material"),
                move_step(
                    "red general legal move triggers draw",
                    "red",
                    (20, 8, 3),
                    1,
                    expected_game_over="draw",
                    expected_game_over_reason="insufficient_material",
                ),
            ],
        ),
        "no_capture_limit": Suite(
            name="no_capture_limit",
            description="验证连续无吃子半步数达到上限后由服务端判和。",
            manual_notes=[
                "运行前请将 config.ini 的 Game/no_capture_half_moves 设置为 4。",
                "请确保 Game/max_half_moves 为 0 或大于 4，避免先触发最大步数判和。",
            ],
            steps=[
                move_step("red pawn forward", "red", (29, 5, 4), 1),
                move_step("black pawn forward", "black", (13, 4, 4), 1),
                move_step("red horse out", "red", (23, 7, 2), 1),
                move_step(
                    "black horse reaches no-capture limit",
                    "black",
                    (7, 2, 6),
                    1,
                    expected_game_over="draw",
                    expected_game_over_reason="no_capture_limit",
                ),
            ],
        ),
        "low_material_no_progress": Suite(
            name="low_material_no_progress",
            description="验证低子力残局连续无吃子达到上限后由服务端判和。",
            manual_notes=[
                "运行前请将 config.ini 的 Game/low_material_no_progress_half_moves 设置为 4。",
                "请确保 Game/no_capture_half_moves 为 0 或大于 4，避免普通无吃子规则干扰预期。",
            ],
            steps=[
                preset_step("load low material preset", "red", "low_material_knights"),
                move_step("red knight out", "red", (23, 5, 1), 1),
                move_step("black knight out", "black", (7, 4, 7), 1),
                move_step("red knight back", "red", (23, 7, 0), 1),
                move_step(
                    "black knight reaches low-material no-progress limit",
                    "black",
                    (7, 2, 8),
                    1,
                    expected_game_over="draw",
                    expected_game_over_reason="low_material_no_progress",
                ),
            ],
        ),
        "horse_leg": Suite(
            name="horse_leg",
            description="验证别马腿：马腿被堵时失败，放开后成功。",
            steps=[
                move_step("red horse blocked by elephant leg", "red", (23, 8, 3), -1, {"red": 1, "black": 0}),
                move_step("red side pawn forward", "red", (31, 5, 0), 1, {"red": 1, "black": 0}),
                move_step("black pawn forward", "black", (13, 4, 4), 1, {"red": 1, "black": 0}),
                move_step("red elephant clears horse leg", "red", (22, 7, 4), 1, {"red": 1, "black": 0}),
                move_step("black pawn 12 forward", "black", (12, 4, 2), 1, {"red": 1, "black": 0}),
                move_step("red horse succeeds after leg cleared", "red", (23, 8, 3), 1, {"red": 1, "black": 0}),
            ],
        ),
        "elephant_eye": Suite(
            name="elephant_eye",
            description="验证卡象眼：象眼被堵时失败，放开后成功。",
            steps=[
                move_step("red elephant diag out", "red", (22, 7, 4), 1),
                move_step("black pawn forward", "black", (13, 4, 4), 1),
                move_step("red horse blocks elephant eye", "red", (23, 8, 3), 1),
                move_step("black pawn 12 forward", "black", (12, 4, 2), 1),
                move_step("red elephant blocked by eye", "red", (22, 9, 2), -1, {"red": 1, "black": 0}),
                move_step("red side pawn forward", "red", (31, 5, 0), 1, {"red": 1, "black": 0}),
                move_step("black pawn 11 forward", "black", (11, 4, 0), 1, {"red": 1, "black": 0}),
                move_step("red horse leaves elephant eye", "red", (23, 7, 5), 1, {"red": 1, "black": 0}),
                move_step("black pawn 14 forward", "black", (14, 4, 6), 1, {"red": 1, "black": 0}),
                move_step("red elephant succeeds after eye opens", "red", (22, 9, 2), 1, {"red": 1, "black": 0}),
            ],
        ),
        "guard_rules": Suite(
            name="guard_rules",
            description="验证回合错误、操作对方棋子、非法 id、同色吃子。",
            steps=[
                move_step(
                    "black moves first",
                    "black",
                    (13, 4, 4),
                    -1,
                    {"red": 0, "black": 0},
                    note="非当前回合抢先出子只拒绝，不计入犯规。",
                    count_violation=False,
                ),
                move_step("red operates black piece", "red", (13, 4, 4), -1, {"red": 1, "black": 0}),
                move_step("red self capture", "red", (24, 9, 1), -1, {"red": 2, "black": 0}),
                move_step("red pawn forward", "red", (29, 5, 4), 1, {"red": 2, "black": 0}),
                move_step("black invalid id 255", "black", (255, 0, 0), -1, {"red": 2, "black": 1}),
                move_step("black self capture", "black", (0, 0, 1), -1, {"red": 2, "black": 2}),
            ],
        ),
        "movement_rules": Suite(
            name="movement_rules",
            description="验证车被挡、兵未过河横走、炮隔山规则。",
            steps=[
                move_step("red pawn forward", "red", (29, 5, 4), 1),
                move_step("black pawn forward", "black", (13, 4, 4), 1),
                move_step("red rook blocked", "red", (24, 5, 0), -1, {"red": 1, "black": 0}),
                move_step("red pawn horizontal before river", "red", (30, 6, 3), -1, {"red": 2, "black": 0}),
                move_step("red side pawn forward", "red", (31, 5, 0), 1, {"red": 2, "black": 0}),
                move_step("black rook blocked", "black", (0, 4, 0), -1, {"red": 2, "black": 1}),
                move_step("black cannon invalid capture", "black", (10, 7, 7), -1, {"red": 2, "black": 2}),
            ],
        ),
        "palace_elephant": Suite(
            name="palace_elephant",
            description="验证士出九宫、象过河。",
            steps=[
                move_step("red advisor diag 1", "red", (21, 8, 4), 1),
                move_step("black pawn forward 12", "black", (13, 4, 4), 1),
                move_step("red advisor diag 2", "red", (21, 7, 5), 1),
                move_step("black pawn 12 forward", "black", (12, 4, 2), 1),
                move_step("red advisor out of palace", "red", (21, 6, 6), -1, {"red": 1, "black": 0}),
                move_step("red elephant diag 1", "red", (22, 7, 4), 1, {"red": 1, "black": 0}),
                move_step("black pawn 11 forward", "black", (11, 4, 0), 1, {"red": 1, "black": 0}),
                move_step("red elephant diag 2", "red", (22, 5, 2), 1, {"red": 1, "black": 0}),
                move_step("black pawn 14 forward", "black", (14, 4, 6), 1, {"red": 1, "black": 0}),
                move_step("red elephant crosses river", "red", (22, 3, 0), -1, {"red": 2, "black": 0}),
            ],
        ),
        "capture_state": Suite(
            name="capture_state",
            description="验证合法吃子后，死子不可再动。",
            steps=[
                move_step("red cannon captures black horse", "red", (26, 0, 1), 1),
                move_step("black pawn forward", "black", (13, 4, 4), 1),
                move_step("red general forward", "red", (20, 8, 4), 1),
                move_step("black dead horse moves", "black", (1, 2, 2), -1, {"red": 0, "black": 1}),
                move_step("black general out of palace", "black", (4, 3, 4), -1, {"red": 0, "black": 2}),
            ],
        ),
        "self_check": Suite(
            name="self_check",
            description="验证送将：走子后让己方将帅受攻击应被拒绝。",
            steps=[
                move_step("red pawn forward", "red", (29, 5, 4), 1),
                move_step("black pawn forward", "black", (13, 4, 4), 1),
                move_step("red pawn captures center pawn", "red", (29, 4, 4), 1),
                move_step("black pawn 12 forward", "black", (12, 4, 2), 1),
                move_step("red pawn exposes flying generals", "red", (29, 4, 5), -1, {"red": 1, "black": 0}),
            ],
        ),
        "three_strikes": Suite(
            name="three_strikes",
            description="验证同一方累计 3 次真实违规后立即判负，并广播终局结果。",
            steps=[
                move_step("red first horse-leg violation", "red", (23, 8, 3), -1, {"red": 1, "black": 0}),
                move_step("red second horse-leg violation", "red", (23, 8, 3), -1, {"red": 2, "black": 0}),
                move_step(
                    "red third horse-leg violation",
                    "red",
                    (23, 8, 3),
                    -1,
                    {"red": 3, "black": 0},
                    expected_game_over="black_win",
                    expected_game_over_reason="violation_limit",
                ),
            ],
        ),
        "repetition_draw": Suite(
            name="repetition_draw",
            description="验证普通重复局面判和。",
            steps=[
                move_step("red horse out", "red", (23, 7, 2), 1),
                move_step("black horse out", "black", (7, 2, 6), 1),
                move_step("red horse back", "red", (23, 9, 1), 1),
                move_step("black horse back", "black", (7, 0, 7), 1),
                move_step("red horse out repeat", "red", (23, 7, 2), 1),
                move_step("black horse out repeat", "black", (7, 2, 6), 1),
                move_step("red horse back repeat", "red", (23, 9, 1), 1),
                move_step(
                    "black horse back repeat",
                    "black",
                    (7, 0, 7),
                    1,
                    expected_game_over="draw",
                    expected_game_over_reason="repetition",
                ),
            ],
        ),
        "perpetual_chase": Suite(
            name="perpetual_chase",
            description="验证长捉：持续追捉的一方判负。",
            steps=[
                move_step("red cannon chase starts", "red", (26, 8, 1), 1),
                move_step("black horse out", "black", (7, 2, 6), 1),
                move_step("red cannon chase returns", "red", (26, 7, 1), 1),
                move_step("black horse back", "black", (7, 0, 7), 1),
                move_step("red cannon chase starts repeat", "red", (26, 8, 1), 1),
                move_step("black horse out repeat", "black", (7, 2, 6), 1),
                move_step("red cannon chase returns repeat", "red", (26, 7, 1), 1),
                move_step("black horse back repeat", "black", (7, 0, 7), 1, expected_game_over="black_win"),
            ],
        ),
        "perpetual_check": Suite(
            name="perpetual_check",
            description="验证长将：持续将军的一方判负。",
            steps=[
                preset_step("load perpetual check preset", "red", "perpetual_check_loop"),
                move_step("red rook checks on file 3", "red", (24, 2, 3), 1),
                move_step("black general sidesteps", "black", (4, 0, 4), 1),
                move_step("red rook checks on file 4", "red", (24, 2, 4), 1),
                move_step("black general returns", "black", (4, 0, 3), 1),
                move_step("red rook checks on file 3 repeat", "red", (24, 2, 3), 1),
                move_step("black general sidesteps repeat", "black", (4, 0, 4), 1),
                move_step("red rook checks on file 4 repeat", "red", (24, 2, 4), 1),
                move_step("black general returns repeat", "black", (4, 0, 3), 1, expected_game_over="black_win"),
            ],
        ),
        "stalemate_or_no_legal_move": Suite(
            name="stalemate_or_no_legal_move",
            description="验证困毙：一方无合法着法时立即判负。",
            steps=[
                preset_step("load stalemate preset", "red", "stalemate_trap"),
                move_step("red rook closes final escape", "red", (24, 1, 5), 1, expected_game_over="red_win"),
            ],
        ),
        "protocol_concat": Suite(
            name="protocol_concat",
            description="探索 TCP 粘包：一次发送两步原始字节，记录 ACK、同步和连接状态。",
            exploratory=True,
            steps=[
                Step(
                    name="black sends two moves in one packet",
                    actor="black",
                    kind="raw",
                    raw=bytes([13, 4, 4, 12, 4, 2]),
                    exploratory=True,
                    note="原始 6 字节：[13,4,4][12,4,2]",
                    ack_timeout_ms=800,
                    sync_timeout_ms=800,
                )
            ],
        ),
        "protocol_partial": Suite(
            name="protocol_partial",
            description="探索 TCP 半包：拆开发送一个请求，记录 ACK、同步和连接状态。",
            exploratory=True,
            steps=[
                Step(
                    name="red sends split packet",
                    actor="red",
                    kind="partial",
                    chunks=[bytes([29, 5]), bytes([4])],
                    delays_ms=[200],
                    exploratory=True,
                    note="先发前 2 字节，再延迟 200ms 发第 3 字节。",
                    ack_timeout_ms=900,
                    sync_timeout_ms=900,
                )
            ],
        ),
    }
    return suites


def list_suites(suites: Dict[str, Suite]) -> None:
    print("Available suites:")
    for name, suite in suites.items():
        tag = "exploratory" if suite.exploratory else "deterministic"
        print(f"- {name}: {suite.description} [{tag}]")


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ChineseChess network auto test client")
    parser.add_argument("--host", default="127.0.0.1", help="server host")
    parser.add_argument("--port", type=int, default=12345, help="server port")
    parser.add_argument(
        "--suite",
        required=True,
        choices=[
            "smoke",
            "security_compat",
            "handshake_security",
            "quick_turn_timer",
            "invalid_then_timeout",
            "max_half_moves",
            "max_half_moves_piece_advantage_red",
            "insufficient_material_draw",
            "no_capture_limit",
            "low_material_no_progress",
            "horse_leg",
            "elephant_eye",
            "guard_rules",
            "movement_rules",
            "palace_elephant",
            "capture_state",
            "self_check",
            "three_strikes",
            "repetition_draw",
            "perpetual_chase",
            "perpetual_check",
            "stalemate_or_no_legal_move",
            "protocol_concat",
            "protocol_partial",
            "list",
        ],
        help="suite name or list",
    )
    parser.add_argument("--timeout-ms", type=int, default=DEFAULT_TIMEOUT_MS, help="socket timeout in ms")
    parser.add_argument("--strict-exploratory", action="store_true", help="treat exploratory exceptions as failures")
    parser.add_argument("--json-out", help="optional json report path")
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    args = parse_args(argv)
    suites = build_suites()
    if args.suite == "list":
        list_suites(suites)
        return 0

    suite = suites[args.suite]
    runner = SuiteRunner(args.host, args.port, args.timeout_ms, args.strict_exploratory)
    ok, results = runner.run_suite(suite)

    if args.json_out:
        report = {
            "suite": suite.name,
            "description": suite.description,
            "host": args.host,
            "port": args.port,
            "timeout_ms": args.timeout_ms,
            "strict_exploratory": args.strict_exploratory,
            "results": results,
        }
        with open(args.json_out, "w", encoding="utf-8") as fp:
            json.dump(report, fp, ensure_ascii=False, indent=2)
        print(f"JSON report written to {args.json_out}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
