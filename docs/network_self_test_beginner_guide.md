# 网络对战自测入门手册

本文面向第一次接触网络对战联调的同学。你不需要先理解 TCP 细节，只要按步骤操作，就可以在一台电脑上启动 1 个 Server 和 2 个 Client，完成连接、通信、走棋和胜负自测。

如果你想看协议字段的完整定义，再阅读 [network_server_integration.md](./network_server_integration.md)。如果你负责开 Server 或组织换组，请阅读 [server_usage.md](./server_usage.md)。本文优先解决“我怎么把它跑起来”。

## 1. 这次自测要启动几个程序

本项目的网络自测需要 3 个运行中的程序：

| 程序 | 数量 | 作用 |
| --- | --- | --- |
| 图形界面 Server | 1 个 | 负责监听端口、接收 red/black 两个客户端、裁判走子是否合法、转发走子 |
| 终端 Client red | 1 个 | 红方客户端，负责发送红方走子 |
| 终端 Client black | 1 个 | 黑方客户端，负责发送黑方走子 |

重要理解：

- Server 不是棋手，它是裁判和转发器。
- 两个 Client 才是棋手。
- 一局必须同时有一个 red 和一个 black。
- 红方先走。

## 2. 开始前要准备什么

### 2.1 准备 Qt 图形程序

图形程序就是项目主程序 `ChineseChess`。推荐用 Qt Creator 构建：

1. 打开 Qt Creator。
2. 选择 `打开项目`。
3. 打开项目根目录下的 `CMakeLists.txt`。
4. 选择可用 Kit，例如 Qt 5.15 或 Qt 6.8。
5. 点击构建。
6. 构建成功后，点击运行，看到主菜单窗口。

如果你已经能运行图形界面，可以跳过这一步。

### 2.2 准备终端 Client

终端 Client 的源码在：

```text
client/client.cpp
```

它是一个 Windows 终端程序，不依赖 Qt，但需要能使用 `g++`。

在项目根目录打开 PowerShell，先确认当前位置正确：

```powershell
pwd
```

你应该看到类似：

```text
E:\Code_field\ChineseChessServer
```

然后编译终端 Client：

```powershell
g++ client\client.cpp -o client\client.exe -lws2_32
```

编译成功后，检查文件是否生成：

```powershell
dir client\client.exe
```

如果能看到 `client.exe`，说明编译完成。

如果提示 `g++` 不是内部或外部命令，说明你的系统还没有配置 C++ 编译器。可以使用 MinGW，或者使用 Qt 安装目录里自带的 MinGW 终端，记得配置环境变量！

## 3. 启动 Server

先启动图形程序，然后按下面步骤操作：

1. 在主菜单点击 `双人网络对战`。
2. 弹出“是否作为[服务器]启动?”时，选择 `Yes`。
3. 进入网络棋盘窗口后，看右侧网络区域。
4. 确认 IP 和 Port。
5. 确认状态文字类似 `服务器已监听` 或 `等待客户端连接并声明角色`。

![image-20260506152405928](C:\Users\28930\AppData\Roaming\Typora\typora-user-images\image-20260506152405928.png)

端口默认一般是：

```text
12345
```

IP 的选择规则：

- 如果在同一台电脑上自测，优先使用 Server 窗口里显示的 IP。
- 如果 Server 显示 `127.0.0.1`，两个 Client 就用 `127.0.0.1`。
- 如果 Server 显示 `192.168.x.x` 或 `10.x.x.x`，两个 Client 就复制这个 IP。
- 两个 Client 的 IP 和 Port 必须和 Server 一致。

注意：

- Server 模式只负责裁判和转发，不要在 Server 窗口里直接点棋子走棋。
- 真正走棋要在两个终端 Client 中输入命令。

## 4. 打开两个 Client 终端

现在需要再打开两个 PowerShell 窗口。

### 4.1 打开 red 客户端

在第一个 PowerShell 中进入项目根目录：

```powershell
cd E:\Code_field\ChineseChessServer
```

启动 red：

```powershell
client\client.exe r 127.0.0.1 12345
```

如果你的 Server IP 不是 `127.0.0.1`，把命令里的 IP 换成 Server 窗口显示的 IP，例如：

```powershell
client\client.exe r 192.168.1.23 12345
```

red 终端可能会停在：

```text
role declaration sent, waiting for handshake confirmation...
```

这是正常的。因为 Server 要等 black 也连接后，才算一局完整对战准备好。

### 4.2 打开 black 客户端

在第二个 PowerShell 中进入项目根目录：

```powershell
cd E:\Code_field\ChineseChessServer
```

启动 black：

```powershell
client\client.exe b 127.0.0.1 12345
```

同样，如果 Server IP 不是 `127.0.0.1`，要替换成 Server 窗口里的 IP。

### 4.3 判断是否连接成功

两个 Client 都连接成功后，red 和 black 终端都应该看到类似输出：

```text
connected to server
role declaration sent, waiting for handshake confirmation...
role handshake accepted: red
```

black 终端会显示：

```text
role handshake accepted: black
```

red 是先手，因此 red 终端会出现：

```text
your turn (red)
input move (id row col, q quit):
```

black 终端会出现：

```text
waiting for opponent move...
```

看到这些内容，说明 Server 和两个 Client 已经连通。

## 5. 怎么输入一步棋

终端 Client 的走棋格式固定为：

```text
id row col
```

含义是：

| 字段 | 含义 |
| --- | --- |
| `id` | 要移动的棋子编号 |
| `row` | 目标行 |
| `col` | 目标列 |

例如：

```text
29 5 4
```

表示移动 `id=29` 的棋子到 `(row=5, col=4)`。

坐标规则：

- 左上角是 `(0,0)`。
- `row` 从上往下递增，范围是 `0..9`。
- `col` 从左往右递增，范围是 `0..8`。

简单坐标图：

```text
      col
      0 1 2 3 4 5 6 7 8
row 0 . . . . . . . . .
    1 . . . . . . . . .
    2 . . . . . . . . .
    3 . . . . . . . . .
    4 . . . . . . . . .
    5 . . . . . . . . .
    6 . . . . . . . . .
    7 . . . . . . . . .
    8 . . . . . . . . .
    9 . . . . . . . . .
```

常用开局棋子：

| id | 阵营 | 棋子 | 初始位置 |
| --- | --- | --- | --- |
| 29 | 红方 | 兵 | `(6,4)` |
| 13 | 黑方 | 卒 | `(3,4)` |
| 23 | 红方 | 马 | `(9,1)` |
| 7 | 黑方 | 马 | `(0,7)` |
| 24 | 红方 | 车 | `(9,0)` |
| 0 | 黑方 | 车 | `(0,0)` |

完整棋子编号表请看 [network_server_integration.md](./network_server_integration.md) 的“棋子 ID 对照表”。

## 6. 跑通第一组走子

下面这组命令可以用来确认 red 和 black 能正常轮流走棋。

### 6.1 red 先走

在 red 终端输入：

```text
29 5 4
```

含义：

- 红方 `id=29` 的兵从 `(6,4)` 前进一步到 `(5,4)`。

red 终端应该看到：

```text
send: 29 5 4
ack: 1
waiting for opponent move...
```

`ack: 1` 表示 Server 接受了这一步。

black 终端应该看到：

```text
sync: 29 5 4
your turn (black)
input move (id row col, q quit):
```

`sync: 29 5 4` 表示 Server 把 red 的走子同步给了 black。

### 6.2 black 再走

在 black 终端输入：

```text
13 4 4
```

含义：

- 黑方 `id=13` 的卒从 `(3,4)` 前进一步到 `(4,4)`。

black 终端应该看到：

```text
send: 13 4 4
ack: 1
waiting for opponent move...
```

red 终端应该看到：

```text
sync: 13 4 4
your turn (red)
input move (id row col, q quit):
```

到这里，最小网络对战链路已经跑通。

## 7. 通信过程到底发生了什么

刚才 red 输入：

```text
29 5 4
```

终端 Client 实际发送给 Server 的是 3 个字节：

```text
[29][5][4]
```

Server 做了几件事：

1. 收到 red 的请求。
2. 判断 red 是否真的轮到走。
3. 判断 `id=29` 是否是 red 的棋子。
4. 调用棋盘规则判断这一步是否合法。
5. 合法则在 Server 内部更新棋盘。
6. 给 red 返回 `ack: 1`。
7. 给 black 转发同步步 `[29][5][4]`。

如果这一步非法，Server 会给发送方返回：

```text
ack: -1
```

客户端收到 `ack: -1` 后，不会切换回合，仍然让当前这一方重新输入。

## 8. ACK、sync、game over 分别是什么意思

终端里最常看到 3 类输出。

### 8.1 `ack`

`ack` 是 Server 给“发送方”的结果。

```text
ack: 1
```

表示本步成功。

```text
ack: -1
```

表示本步失败。

### 8.2 `sync`

`sync` 是 Server 给“对手方”的同步消息。

```text
sync: 29 5 4
```

表示对手刚刚成功移动了 `id=29` 到 `(5,4)`。

### 8.3 `game over`

`game over` 表示 Server 判定对局结束。

```text
game over: red_win (1)
```

表示红方胜。

```text
game over: black_win (2)
```

表示黑方胜。

```text
game over: draw (3)
```

表示和棋。

## 9. 做一个非法走子自测

这个测试用来确认 Server 会拒绝非法请求。

前提：

- red 已经走完 `29 5 4`。
- 现在轮到 black。

在 black 终端输入一个非法走法：

```text
13 3 5
```

原因：

- 黑方 `id=13` 的卒初始在 `(3,4)`。
- 黑卒没过河前不能横走。
- 走到 `(3,5)` 是横走，所以非法。

black 终端应该看到：

```text
send: 13 3 5
ack: -1
violations: 1/3
move rejected, still your turn
```

重点：

- `ack: -1` 表示 Server 拒绝这一步。
- `violations: 1/3` 表示 black 已经违规 1 次。
- `still your turn` 表示还是 black 继续走。

此时 black 可以改输入合法走法：

```text
13 4 4
```

## 10. 做一个胜负自测

最快看到胜负结果的方法，是让同一方连续提交 3 次非法走子。

前提：

- red 已经走完 `29 5 4`。
- 现在轮到 black。

在 black 终端连续输入 3 次：

```text
13 3 5
```

每次失败后，black 都会继续保持自己的回合，所以可以重复输入。

第 1 次会看到：

```text
ack: -1
violations: 1/3
```

第 2 次会看到：

```text
ack: -1
violations: 2/3
```

第 3 次会看到：

```text
ack: -1
violations: 3/3
game over: red_win (1)
```

red 终端也会收到终局通知：

```text
game over: red_win (1)
```

这说明 Server 判定 black 违规 3 次，red 获胜。

## 11. 正常对局有哪些胜负规则

当前 Server 会按这些规则裁定对局：

| 结果 | 说明 |
| --- | --- |
| 红方胜 | 黑方将被吃、黑方无合法着法、黑方违规 3 次、黑方长将/长捉判负 |
| 黑方胜 | 红方帅被吃、红方无合法着法、红方违规 3 次、红方长将/长捉判负 |
| 和棋 | 重复局面不满足单边长将或单边长捉时判和 |

对新手自测来说，先重点掌握两种：

- 合法走子会返回 `ack: 1`。
- 同一方 3 次非法走子会输。

## 12. 三个窗口应该怎么摆

建议这样摆窗口：

```text
左边：Qt 图形 Server
右上：red 终端
右下：black 终端
```

观察方式：

- Server 窗口看连接状态和棋盘变化。
- red 终端输入红方走子。
- black 终端输入黑方走子。
- 两个终端互相观察 `ack` 和 `sync`。

如果你只看一个窗口，很容易不知道当前卡在哪个阶段。

## 13. 常见问题和解决方法

### 13.1 `connect failed`

含义：

- Client 没有连上 Server。

排查：

- Server 是否已经进入 `双人网络对战` 并选择 `Yes` 作为服务器。
- Server 状态是否显示正在监听。
- Client 命令里的 IP 是否等于 Server 窗口显示的 IP。
- Client 命令里的 Port 是否等于 Server 窗口显示的 Port。
- 如果跨电脑连接，Windows 防火墙是否拦截了程序。

### 13.2 red 一直卡在等待握手

可能现象：

```text
role declaration sent, waiting for handshake confirmation...
```

原因：

- Server 要等 red 和 black 都连接后才会正式完成握手。

解决：

- 再打开一个终端启动 black。
- 确认 black 使用的是 `b`，不是又启动了一个 `r`。

### 13.3 `role handshake failed: requested role is already occupied`

含义：

- 这个角色已经有人占用了。

常见原因：

- 两个终端都用了 `r`。
- 两个终端都用了 `b`。

解决：

- 一端使用：

```powershell
client\client.exe r <server_ip> 12345
```

- 另一端使用：

```powershell
client\client.exe b <server_ip> 12345
```

### 13.4 输入后出现 `invalid input`

含义：

- 终端 Client 认为你的输入格式不对。

正确格式：

```text
id row col
```

例如：

```text
29 5 4
```

常见错误：

- 少输入一个数字。
- 多输入了逗号。
- `id` 不在 `0..31`。
- `row` 不在 `0..9`。
- `col` 不在 `0..8`。

### 13.5 `ack: -1`

含义：

- Server 收到了你的请求，但判定这一步非法。

可能原因：

- 没轮到你走。
- 你操作了对方棋子。
- 目标坐标超出棋盘。
- 这枚棋子的走法不符合象棋规则。
- 这一步会让己方将/帅被攻击。
- 这枚棋子已经被吃掉。

解决：

- 看当前是不是自己的回合。
- 查棋子 id 是否属于自己。
- 换一个明确合法的走法再试。

### 13.6 `unexpected ack value`

含义：

- 客户端在等待 ACK 时读到了不是 `1` 或 `-1` 的内容。

常见原因：

- 客户端和服务端版本不一致。
- 旧客户端和新服务端混用。
- 收包状态错位。

解决：

- 重新编译 `client/client.cpp`。
- 重新启动 Server 和两个 Client。
- 确保所有程序都来自同一份代码。

### 13.7 Server 窗口里不能直接走棋

这是正常的。

当前自测模型中：

- Server 是裁判。
- red Client 和 black Client 是棋手。
- Server 模式不直接执棋。

请在 red / black 两个终端里输入走子。

## 14. 推荐课堂自测流程

课堂上建议按这个顺序带学生操作：

1. 打开 Qt 图形程序。
2. 进入 `双人网络对战`，选择 `Yes` 作为 Server。
3. 记下 Server 窗口显示的 IP 和 Port。
4. 编译终端 Client。
5. 打开 red 终端并连接。
6. 打开 black 终端并连接。
7. red 输入 `29 5 4`。
8. black 观察 `sync: 29 5 4`。
9. black 输入 `13 4 4`。
10. red 观察 `sync: 13 4 4`。
11. 重新开一局或继续走。
12. 演示 black 连续 3 次非法走子，观察 `game over: red_win (1)`。

这一套流程跑通后，学生就已经理解了：

- Server 怎么启动。
- Client 怎么连接。
- red / black 怎么声明角色。
- 走子怎么发给 Server。
- Server 怎么通过 ACK 告诉发送方结果。
- Server 怎么把成功走子同步给对手。
- Server 怎么通知胜负。

## 15. 一句话总结

网络对战自测可以记成这条链：

```text
启动 Server
    ↓
启动 red Client 和 black Client
    ↓
角色握手成功
    ↓
red 发送走子
    ↓
Server 裁判
    ↓
发送方收到 ACK
    ↓
对手方收到 sync
    ↓
双方轮流走到终局
```

先把这条链跑通，再去看 [network_server_integration.md](./network_server_integration.md) 的协议字段，会容易很多。
