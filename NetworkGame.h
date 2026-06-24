// SPDX-License-Identifier: GPL-3.0-or-later
// SPDX-FileCopyrightText: 2019-2026 XMuli & Contributors
// SPDX-GitHub: https://github.com/XMuli/ChineseChess
// SPDX-Author: XMuli <xmulitech@gmail.com>

#ifndef NETWORKGAME_H
#define NETWORKGAME_H

#include "ChessBoard.h"
#include <QElapsedTimer>
#include <QHash>
#include <QTcpServer>
#include <QTcpSocket>

//定义协议：
//第一个字节：表示点击的棋子ID；第二个字节：表示点击的行row，第三个字节：表示点击的列col

class NetworkGame : public ChessBoard
{
    Q_OBJECT

    enum class Role : quint8 {
        None = 0,
        Red = 1,
        Black = 2,
    };

public:
    explicit NetworkGame(bool isServer, bool localIsRed = false);
    ~NetworkGame() = default;
    void initUI();
    void clickPieces(int checkedID, int& row, int& col) override;
    void back() override;

public slots:
    void slotNewConnection();
    void slotClientReadyRead();
    void onBtnTryConnect();
    void handleServerEndpointChange();

private slots:
    void onMoveTimeout();
    void onGameDurationTimeout();
    void onNetworkRestartClicked();

private:
    bool loadTestPreset(quint8 presetId);
    void sendGameOverPacket();
    void sendNewRoundPacket();
    void loadGameConfig();
    void restartMoveTimer();
    void ensureMoveTimerRunningForCurrentTurn();
    void stopMoveTimer();
    void startGameDurationTimer();
    void stopGameDurationTimer();
    void startNetworkRoundTimers();
    void stopNetworkRoundTimers();
    void resetNetworkRound(bool startTimers);
    void clearServerClientsForNextGroup();
    void updateGameLimitDisplay();
    void populateLocalIpChoices(const QStringList& candidates = QStringList(), const QString& preferredIp = QString());
    QString currentIpText() const;
    static Role roleFromCode(quint8 code);
    static quint8 roleToCode(Role role);
    static QString roleLabel(Role role);
    bool localRoleIsRed() const;
    bool remoteRoleIsRed() const;
    bool bothRolesReady() const;
    int findOccupantId(int row, int col) const;
    void updateConnectionStatus(const QString& overrideText = QString());
    void sendRoleStatus(QTcpSocket* socket, quint8 status);
    void disconnectSocketWithRoleStatus(QTcpSocket* socket, quint8 status, const QString& text);
    void finalizeHandshakeIfReady();
    void handleSocketDisconnected(QTcpSocket* socket);
    void handleServerReadyRead(QTcpSocket* socket);
    void processClientBuffer();
    void processServerPacket(QTcpSocket* fromTcpSocket, const QByteArray& packet);
    void handleRemoteGameOver(quint8 code, quint8 reason);
    void handleRemoteNewRound();

    bool m_isServerHost;
    Role m_localRole;
    bool m_clientHandshakeDone;
    bool m_waitingForAck;
    bool m_expectOptionalGameOver;
    QByteArray m_clientBuffer;
    QHash<QTcpSocket*, QByteArray> m_serverBuffers;
    QHash<QTcpSocket*, Role> m_serverRoles;
    QTcpServer* m_tcpServer;
    QTcpSocket* redTcpSocket;
    QTcpSocket* blackTcpSocket;
    QTcpSocket* m_tcpSocket;
    QTimer* m_moveTimer;
    QTimer* m_gameDurationTimer;
    QElapsedTimer m_moveTimerClock;
    bool m_moveTimerActive;
    bool m_moveTimerSideRed;
    int m_moveTimerStepCount;
    int m_moveTimeoutSec;
    int m_maxGameDurationSec;
    int m_configPort;
};

#endif // NETWORKGAME_H
