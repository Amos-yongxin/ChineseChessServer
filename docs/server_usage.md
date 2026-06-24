# Server 使用说明

本文面向比赛组织者、老师和负责开 Server 的同学，说明图形界面 Server 的启动、配置、监听、重开局、换组和常见问题处理。

如果你是第一次完整联调 1 个 Server + 2 个 Client，请先看 [network_self_test_beginner_guide.md](./network_self_test_beginner_guide.md)。如果你要实现自己的 Client，请看 [network_server_integration.md](./network_server_integration.md)。

## 1. Server 的职责

网络对战中一共需要 3 个程序：

| 程序 | 数量 | 作用 |
| --- | --- | --- |
| 图形界面 Server | 1 个 | 监听端口、接收 red/black、裁判走子、转发走子、广播终局 |
| red Client | 1 个 | 红方棋手，红方先走 |
| black Client | 1 个 | 黑方棋手 |

重要规则：

- Server 不是棋手，不要在 Server 棋盘上直接点棋子走棋。
- 一局必须恰好有一个 red 和一个 black。
- Client 连接后必须声明角色；Server 等 red/black 都声明成功后才开始计时，并关闭监听端口，只保留本局两条连接。
- 所有胜负、超时、和棋、犯规累计、对局中断线判负都以 Server 裁定为准。

## 2. 启动 Server

1. 启动图形程序 `ChineseChess.exe`。
2. 在主菜单点击 `双人网络对战`。
3. 弹出“是否作为[服务器]启动?”时，选择 `Yes`。
4. 进入网络棋盘窗口后，确认右侧网络区域显示 IP 和 Port。
5. 点击或确认 `监听` 状态，等待 red/black 两个 Client 加入。

常用端口默认为：

```text
12345
```

本机自测时推荐使用：

```text
127.0.0.1:12345
```

局域网比赛时，Client 应连接 Server 窗口中显示的局域网 IP，例如：

```text
192.168.x.x:12345
10.x.x.x:12345
```

如果 Server 监听在 `0.0.0.0`，表示接受本机所有网卡连接；Client 不能直接填 `0.0.0.0`，应填写实际可达的 `127.0.0.1` 或局域网 IP。

## 3. 配置文件

Server 从程序运行目录读取：

```text
bin/config.ini
```

注意：通常不是源码根目录下的 `config.ini`。比赛前请优先检查 `bin/config.ini`。

当前常用配置示例：

```ini
[Game]
move_timeout_sec=8
max_game_duration_sec=1200
max_half_moves=160
no_capture_half_moves=80
low_material_no_progress_half_moves=40
insufficient_material_draw=true

[Server]
port=12345
```

配置含义：

| 配置项 | 含义 |
| --- | --- |
| `move_timeout_sec` | 单步限时，当前方超时判负；`0` 表示禁用 |
| `max_game_duration_sec` | 整局最长时间，到时触发终局裁定；`0` 表示禁用 |
| `max_half_moves` | 最大半步数，到达后触发终局裁定；`0` 表示禁用 |
| `no_capture_half_moves` | 连续无吃子半步数，到达后触发终局裁定；`0` 表示禁用 |
| `low_material_no_progress_half_moves` | 低子力残局连续无吃子半步数，到达后触发终局裁定；`0` 表示禁用 |
| `insufficient_material_draw` | 双方无车、马、炮、兵/卒时是否立即触发终局裁定 |
| `port` | Server 默认监听端口 |

修改配置后，建议重新打开 Server，或在 Server 窗口中重新监听/重新开局，使新配置被读取。

## 4. 连接与角色

Server 等待两个 Client：

- 一个声明为 `red`。
- 一个声明为 `black`。

状态文字含义：

| 状态 | 含义 |
| --- | --- |
| `服务器已监听，等待客户端连接并声明角色` | Server 已准备好，等待 Client |
| `red 已声明角色，等待 black 加入` | 红方已连接，黑方未连接 |
| `black 已声明角色，等待 red 加入` | 黑方已连接，红方未连接 |
| `角色握手完成：red 与 black 已就绪，监听端口已关闭，可以开始对局` | 双方已连接，对局开始，红方先走；监听端口已关闭，外部新连接不会再进入本局 |

如果两个 Client 都声明 red，或都声明 black，后来的连接会被 Server 拒绝。双方握手完成后，Server 会关闭监听端口；换下一组时需要重新点击 `监听`。

## 5. 按钮语义

### 5.1 重新游戏

`重新游戏` 用于同一组 red/black 快速开始下一盘。

它会：

- 保留当前 red/black 连接。
- 重置棋盘、违规次数、棋谱、终局状态和计时。
- 向双方发送新局通知 `[0xFA][0x00][0x00]`。
- 新一局仍由红方先走。

它不会：

- 断开当前 Client。
- 释放 red/black 角色给下一组。

### 5.2 监听

`监听` 用于换下一组。

它会：

- 停止当前局计时。
- 断开当前 red/black Client。
- 清空旧连接、旧缓冲和角色状态。
- 重置棋盘。
- 继续在当前 IP/Port 等待下一组 red/black 连接。

因此：

- 同一组下一盘，点击 `重新游戏`。
- 换下一组同学，点击 `监听`。

## 6. 对局结束与裁定

Server 会自动广播终局结果，Client 应以 Server 结果为准。

常见终局原因：

| 原因 | 结果 |
| --- | --- |
| 将死/将帅被吃 | 胜负 |
| 困毙/无合法着法 | 当前无子可走方判负 |
| 单步超时 | 当前应走方判负 |
| 犯规累计 3 次 | 犯规方判负 |
| 对局中断线 | 断线方判负 |
| 长将 | 长将方判负 |
| 长捉 | 长捉方判负 |
| 重复局面 | 触发终局裁定，子数多者胜；子数相同才和棋 |
| 整局最长时间到达 | 触发终局裁定，子数多者胜；子数相同才和棋 |
| 最大半步数到达 | 触发终局裁定，子数多者胜；子数相同才和棋 |
| 连续无吃子到达上限 | 触发终局裁定，子数多者胜；子数相同才和棋 |
| 低子力残局无进展到达上限 | 触发终局裁定，子数多者胜；子数相同才和棋 |
| 双方无进攻子力 | 触发终局裁定，子数多者胜；子数相同才和棋 |

Server 右侧面板会显示最长对局限制，例如：

```text
最长对局：20:00，达到后触发终局裁定
```

如果配置为 `max_game_duration_sec=0`，则显示未启用。

## 7. 推荐比赛流程

单盘流程：

1. 检查 `bin/config.ini`。
2. 启动 Server，确认 IP/Port。
3. 点击 `监听`，等待 red/black 加入。
4. 确认双方握手完成。
5. 红方开始走棋。
6. 对局结束后记录结果。

同一组再下一盘：

1. 点击 `重新游戏`。
2. 双方 Client 同步进入新局。
3. 红方重新先走。

换下一组：

1. 点击 `监听`。
2. 当前 red/black 会被断开。
3. 下一组重新连接并声明 red/black。

## 8. 常见问题

### 8.1 Client 连不上 Server

检查：

- Server 是否正在监听。
- Client 填写的 IP 是否是 Server 窗口显示的实际 IP。
- Client 端口是否和 Server 一致。
- 本机自测是否使用 `127.0.0.1`。
- 防火墙是否拦截。

### 8.2 修改配置后没有生效

优先检查是否改的是：

```text
bin/config.ini
```

不是源码根目录的 `config.ini`。

### 8.3 上一组 Client 还占着 red/black

点击 `监听`。这会断开当前 red/black 并等待下一组。

不要用 `重新游戏` 换组；`重新游戏` 是给同一组下一盘用的。

### 8.4 棋局刚开始就有人超时

检查：

- red/black 是否都已经握手完成。
- 红方是否知道握手完成后就是红方回合。
- `move_timeout_sec` 是否设置过短。
- Client 是否在等待错误的输入或卡在策略程序里。

### 8.5 黑方突然出现“操作红方棋子”的犯规

例如：

```text
黑方 犯规：非法走子 id=25 -> (7,4)
```

`id=25` 是红方炮，说明 black Client 发出了红方棋子的走子请求。通常是：

- black Client 错用了红方策略。
- black Client 把翻转后的显示坐标当成协议坐标。
- 程序硬编码了红方开局。

协议里的 `id,row,col` 永远使用 Server 棋盘的固定棋子 ID 和绝对坐标。

### 8.6 点击重新游戏后想让下一组连接

这是按钮用错了。

- `重新游戏`：同一组下一盘，不断开。
- `监听`：断开当前组，等待下一组。

## 9. 相关文档

- [network_self_test_beginner_guide.md](./network_self_test_beginner_guide.md)：从零启动 1 个 Server + 2 个 Client。
- [client_usage.md](./client_usage.md)：终端 Client 使用说明。
- [network_server_integration.md](./network_server_integration.md)：网络协议与 Client 接入细节。
- [tournament_rules.md](./tournament_rules.md)：课堂比赛组织规则。
