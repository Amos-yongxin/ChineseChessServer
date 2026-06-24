# 中国象棋网络对战平台 · 课程收尾总结 PPT 大纲

> C++ 大作业考核项目 · 共 20 页
>
> 课程定位：以 Qt 为平台，深化 C++ 编程认知，培养真实项目的代码能力

---

## 第 1 页 · 封面

**主标题**：用 C++ 做一个中国象棋网络对战平台

**副标题**：Qt 平台实战 · C++ 大作业课程收尾总结

**视觉元素**：项目运行截图（棋盘界面）+ 项目 GitHub 地址

**备注**：本课程以 Qt Widgets 为载体，目标不是"学 Qt"，而是通过一个真实项目，让大家对 C++ 有充分的认识，并具备独立完成中等规模工程的代码能力。

---

## 第 2 页 · 我们为什么选择这个项目

**标题**：一个好的 C++ 练习项目，需要具备什么？

**内容**：

| 要求 | 本项目的体现 |
|------|------------|
| 有真实的业务逻辑 | 象棋规则系统，不是玩具代码 |
| 涉及多种 C++ 特性 | 类、继承、指针、数组、状态机 |
| 有可见的运行结果 | 图形界面，所见即所得 |
| 规模适中，可以完整理解 | ~20 个源文件，结构清晰 |
| 可以持续扩展 | AI、网络、残局，方向很多 |

**核心观点**：C++ 不应该只在控制台里打印 Hello World，它应该驱动真实的程序。

---

## 第 3 页 · 课程全景：五讲的知识路径

**标题**：每一讲解决一个核心问题

```
第 1 讲              第 2 讲              第 3 讲
Qt 工程结构    →    棋盘渲染系统    →    点击交互与规则

                                              ↓

                    第 5 讲              第 4 讲
               状态管理与悔棋    ←    完整规则与终局判定

                    ↓
               网络对战协议（扩展）
```

**C++ 视角下的对应关系**：

| 讲次 | 表面内容 | C++ 核心训练 |
|------|---------|------------|
| 第 1 讲 | Qt 工程结构 | 多文件工程组织、编译链接 |
| 第 2 讲 | 棋盘渲染 | 类的设计、成员变量、虚函数重写 |
| 第 3 讲 | 点击落子 | 状态机、函数分层、指针操作 |
| 第 4 讲 | 完整规则 | 算法设计、条件判断、递归思维 |
| 第 5 讲 | 状态管理 | 数据结构（栈）、对象生命周期 |

---

## 第 4 页 · 第 1 讲回顾：C++ 工程是怎么组织的

**标题**：从单文件到多文件工程

**核心认知**：

一个真实的 C++ 项目，不是一个 `.cpp` 文件，而是：

```
ChineseChessServer/
├── main.cpp                  ← 程序入口
├── ChessBoard.h / .cpp       ← 棋盘类（声明 + 实现分离）
├── ChessPieces.h / .cpp      ← 棋子类
├── NetworkGame.h / .cpp      ← 网络模式类
├── CMakeLists.txt            ← 构建配置
├── ChessBoard.ui             ← 界面描述文件
└── resources/res.qrc         ← 资源清单
```

**重点**：`.h` 和 `.cpp` 的分离不是 Qt 的要求，是 C++ 的工程惯例。
头文件声明接口，源文件实现细节，这是大型项目可维护的基础。

**Qt 的三个自动化工具**：

- `AUTOMOC`：处理信号槽的元对象代码生成
- `AUTOUIC`：将 `.ui` 文件编译为 C++ 类
- `AUTORCC`：将 `.qrc` 资源打包进二进制

---

## 第 5 页 · 第 1 讲回顾：C++ 程序的启动过程

**标题**：`main()` 之后发生了什么

**代码核心**：

```cpp
// main.cpp
int main(int argc, char *argv[]) {
    QApplication a(argc, argv);   // 初始化 Qt 运行时
    ChooseMainWindow w;           // 构造主窗口对象（栈上）
    w.show();                     // 显示窗口
    return a.exec();              // 进入事件循环，阻塞在这里
}
```

**C++ 知识点**：

- `QApplication a` — 栈上对象，离开作用域自动析构
- `a.exec()` — 事件循环，本质是一个 `while(!quit)` 的消息泵
- 程序不是"从上到下执行完就结束"，而是"等待事件、响应事件"

**认知升级**：GUI 程序 = 事件驱动程序，这是与控制台程序最本质的区别。

---

## 第 6 页 · 第 2 讲回顾：类的设计与继承

**标题**：`ChessBoard` 是怎么设计的

**继承关系**：

```cpp
QMainWindow          // Qt 提供的基类
    └── ChessBoard   // 我们的棋盘类，继承并扩展
```

**重写虚函数**：

```cpp
// 在 ChessBoard.h 中声明
protected:
    void paintEvent(QPaintEvent *event) override;       // 重写绘制
    void mouseReleaseEvent(QMouseEvent *event) override; // 重写鼠标
```

**C++ 知识点**：

- `override` 关键字：明确告诉编译器这是重写，拼错函数名会报错
- 虚函数机制：Qt 在合适的时机调用我们重写的版本（多态）
- `protected`：子类可以访问，外部不能访问

**核心认知**：继承不是为了"复用代码"，更重要的是"接入框架的扩展点"。

---

## 第 7 页 · 第 2 讲回顾：数据驱动界面

**标题**：棋盘上的 32 个棋子是怎么管理的

**数据结构**：

```cpp
// ChessBoard.h
ChessPieces m_ChessPieces[32];  // 32 个棋子，固定数组
int m_nSelectID;                 // 当前选中的棋子 ID，-1 表示无
int m_nCheckedID;                // 被将军的将帅 ID
bool m_bIsRed;                   // 当前轮到红方走
bool m_bIsOver;                  // 对局是否结束
```

**渲染逻辑**：

```cpp
void ChessBoard::paintEvent(QPaintEvent *) {
    QPainter painter(this);
    // 遍历数组，根据每个棋子的状态决定怎么画
    for (int i = 0; i < 32; i++) {
        if (m_ChessPieces[i].isAlive())
            drawChessPiece(painter, m_ChessPieces[i]);
    }
}
```

**核心认知**：界面是数据的"投影"。改变数据，调用 `update()`，界面自动更新。这是现代 UI 开发的基础思想。

---

## 第 8 页 · 第 3 讲回顾：函数的分层设计

**标题**：一次点击，经过了多少层函数？

**调用链**：

```
mouseReleaseEvent()        ← 第 1 层：Qt 事件入口
    ↓
getRealPoint()             ← 第 2 层：坐标转换（纯计算）
    ↓
clickPieces()              ← 第 3 层：业务分发
    ↓
trySelectStone()           ← 第 4 层：选棋逻辑
tryMoveStone()             ← 第 4 层：走棋逻辑
    ↓
canMove()                  ← 第 5 层：规则校验
    ↓
doMoveStone()              ← 第 6 层：状态提交
    ↓
update()                   ← 触发重绘
```

**C++ 知识点**：

- 每个函数只做一件事，职责单一
- 上层函数组织流程，下层函数实现细节
- 函数命名即文档：`tryMoveStone` 比 `func2` 清晰一百倍

---

## 第 9 页 · 第 3 讲回顾：状态机与成员变量

**标题**：用一个 `int` 管理交互状态

**状态机设计**：

```
初始状态：m_nSelectID = -1
        ↓
用户点击己方棋子
        ↓
m_nSelectID = 棋子ID  （进入"已选中"状态）
        ↓
用户点击目标格子
        ↓
canMove() 校验
    ├─ 合法 → doMoveStone()，m_nSelectID = -1（回到初始）
    └─ 非法 → 不动，保持选中状态 或 重新选棋
```

**C++ 知识点**：

- 成员变量 `m_nSelectID` 在对象的整个生命周期内持久存在
- 这是与局部变量最本质的区别：局部变量函数返回就消失了
- 状态机是 UI 交互、游戏逻辑、网络协议的通用设计模式

---

## 第 10 页 · 第 4 讲回顾：规则系统的分层架构

**标题**：复杂规则是怎么组织成可维护的代码的

**三层结构**：

```cpp
// 第一层：棋种规则（每种棋子一个函数）
bool canMoveJU(int id, int row, int col);   // 车
bool canMoveMA(int id, int row, int col);   // 马
bool canMovePAO(int id, int row, int col);  // 炮
bool canMoveBING(int id, int row, int col); // 兵
// ...

// 第二层：规则分发器
bool canMove(int id, int row, int col) {
    int type = getType(id);
    if (type == JU)  return canMoveJU(id, row, col);
    if (type == MA)  return canMoveMA(id, row, col);
    // ...
}

// 第三层：全局合法性
bool wouldCauseSelfCheck(int id, int row, int col);
```

**C++ 知识点**：

- 函数重载 vs 分发器：用一个统一入口屏蔽内部复杂性
- 每个规则函数独立，可以单独测试，互不干扰
- 这是"开闭原则"的实践：新增棋种只需加一个函数，不改已有代码

---

## 第 11 页 · 第 4 讲回顾：试走回滚模式

**标题**：怎么判断"走这步棋会不会送将"

**问题**：走棋之前，需要知道走完之后将帅是否暴露在攻击下。但不能真的走了再看。

**解法（试走回滚）**：

```cpp
bool ChessBoard::wouldCauseSelfCheck(int id, int row, int col) {
    // 1. 临时执行这步棋（修改数组）
    int oldRow = m_ChessPieces[id].row();
    int oldCol = m_ChessPieces[id].col();
    int killedId = getStoneId(row, col);
    if (killedId != -1) m_ChessPieces[killedId].setAlive(false); // 临时吃子
    m_ChessPieces[id].setPos(row, col);

    // 2. 检查将军状态
    bool inCheck = isSideInCheck(isRed(id));

    // 3. 回滚（恢复数组）
    m_ChessPieces[id].setPos(oldRow, oldCol);
    if (killedId != -1) m_ChessPieces[killedId].setAlive(true);

    return inCheck;
}
```

**C++ 知识点**：用局部变量保存旧状态，操作完成后手动恢复。这是数据库"事务回滚"的简化版本。

---

## 第 12 页 · 第 5 讲回顾：数据结构的实际应用

**标题**：栈结构是怎么支撑悔棋的

**`ChessStep` 数据结构**：

```cpp
struct ChessStep {
    int m_nMoveID;    // 移动的棋子 ID
    int m_nKillID;    // 被吃的棋子 ID（-1 表示没有吃子）
    int m_nRowFrom, m_nColFrom;  // 起始位置
    int m_nRowTo,   m_nColTo;    // 目标位置
};
```

**悔棋逻辑**：

```
走棋时：m_ChessSteps.push_back(step)   ← 压栈
悔棋时：step = m_ChessSteps.back()     ← 取栈顶
        m_ChessSteps.pop_back()        ← 弹出
        back(step)                     ← 按记录反向恢复
```

**C++ 知识点**：

- `std::vector` 当栈用：`push_back` / `back` / `pop_back`
- 结构体 `struct`：把相关数据打包成一个整体
- 核心思想：记录足够的信息，才能让操作可逆

---

## 第 13 页 · 第 5 讲回顾：局面快照与重复判定

**标题**：怎么知道棋局陷入了循环

**局面编码**：

```cpp
QString ChessBoard::boardSignature() {
    QString sig;
    for (int i = 0; i < 32; i++) {
        if (m_ChessPieces[i].isAlive())
            sig += QString("%1:%2:%3,").arg(i)
                       .arg(m_ChessPieces[i].row())
                       .arg(m_ChessPieces[i].col());
    }
    sig += m_bIsRed ? "R" : "B"; // 加上轮到哪方走
    return sig;
}
```

**重复判定**：每步棋后把签名存入 `m_positionHistory`，出现 3 次相同签名即为重复局面。

**C++ 知识点**：

- 把复杂对象"序列化"成字符串，再用字符串做比较
- `QString` / `std::string` 的拼接与查找
- 两套历史（步历史 + 局面历史）服务不同需求，不要混用

---

## 第 14 页 · 网络对战：TCP 协议设计

**标题**：两台电脑之间怎么传递走棋信息

**协议设计**：

| 报文类型 | 字节格式 | 说明 |
|---------|---------|------|
| 角色声明 | `[0xFB][role]` | 连接后第一个包，1=红方 2=黑方 |
| 走子请求 | `[id][row][col]` | 3 字节，客户端发给服务端 |
| ACK 应答 | `[0x01]` 或 `[0xFF]` | 服务端裁判结果 |
| 同步步 | `[id][row][col]` | 服务端广播给对手 |
| 终局通知 | `[0xFD][result][reason]` | result: 1=红胜 2=黑胜 3=和棋；reason 表示终局原因 |

**设计原则**：服务端是裁判，客户端只负责展示和输入。规则判定永远在服务端，客户端无法作弊。

**C++ 知识点**：TCP 字节流、`QTcpSocket`、粘包处理（半包/粘包是网络编程必须面对的问题）。

---

## 第 15 页 · C++ 核心特性在项目中的体现

**标题**：这个项目用到了哪些 C++ 知识

**汇总表**：

| C++ 特性 | 在项目中的体现 | 对应位置 |
|---------|-------------|---------|
| 类与对象 | `ChessBoard`、`ChessPieces`、`ChessStep` | 全项目 |
| 继承与多态 | `ChessBoard` 继承 `QMainWindow`，重写虚函数 | ChessBoard.h |
| 成员变量与生命周期 | `m_ChessPieces[32]`、`m_nSelectID` | ChessBoard.h |
| 数组与遍历 | 32 个棋子的固定数组 | ChessBoard.cpp |
| `std::vector` | 步历史栈、局面历史列表 | ChessBoard.cpp |
| 结构体 | `ChessStep` 打包步骤数据 | ChessStep.h |
| 函数分层 | 规则系统三层架构 | ChessBoard.cpp |
| 引用与指针 | Qt 信号槽、事件参数 | 全项目 |
| 字符串操作 | 局面签名编码 | ChessBoard.cpp |
| 网络编程 | `QTcpSocket` / `QTcpServer` | NetworkGame.cpp |

---

## 第 16 页 · 代码能力的三个层次

**标题**：从"能写代码"到"会写代码"

**第一层：能跑起来**

> 代码能编译、能运行、功能基本正确。
> 这是入门，也是大多数初学者停留的地方。

**第二层：可读、可维护**

> 函数命名清晰，职责单一，别人能看懂你的代码。
> `tryMoveStone()` 比 `func2()` 好，`m_nSelectID` 比 `x` 好。

**第三层：可扩展、可测试**

> 新增一种棋子规则，只需加一个函数，不改已有代码。
> 每个函数可以独立测试，出了 bug 能快速定位。

**本课程的目标**：带大家从第一层走向第二层，并初步感受第三层的设计思想。

---

## 第 17 页 · 常见问题与经验总结

**标题**：做这个项目，大家踩过哪些坑

**问题 1：头文件循环引用**

> `.h` 文件互相 `#include` 导致编译报错。
> 解法：前向声明（`class ChessBoard;`）+ 只在 `.cpp` 里 `#include`。

**问题 2：指针悬空 / 野指针**

> `delete` 之后还在用，或者忘记初始化。
> Qt 的父子对象机制帮我们管理了大部分窗口对象的生命周期。

**问题 3：`update()` 没有立即重绘**

> `update()` 只是"请求重绘"，不是立即执行。Qt 会在事件循环空闲时批量处理。
> 不要在同一个函数里调用多次 `update()` 期望看到中间状态。

**问题 4：信号槽连接失败**

> 类没有 `Q_OBJECT` 宏，或者信号/槽的参数类型不匹配。
> 编译时不报错，运行时静默失败——这是 Qt 初学者最容易忽略的坑。

---

## 第 18 页 · 项目扩展方向

**标题**：做完大作业之后，还可以往哪里走

| 方向 | 需要学什么 | 难度 |
|------|----------|------|
| AI 对战（Minimax + Alpha-Beta 剪枝） | 递归、树搜索、评估函数 | ★★★ |
| 棋谱导入导出（PGN 格式） | 文件 I/O、字符串解析 | ★★ |
| 观战模式（第三方客户端） | 服务端广播、多连接管理 | ★★ |
| 移动端适配（Qt for Android） | 触摸事件、屏幕适配 | ★★★ |
| 在线匹配（房间系统） | 数据库、会话管理 | ★★★★ |
| 残局题库扩展 | 数据设计、文件格式 | ★ |

**建议**：先把 AI 对战做出来。Minimax 算法是算法课的经典内容，在象棋这个场景里实现它，比在白纸上推导要有趣得多。

---

## 第 19 页 · 考核要点回顾

**标题**：大作业评分关注什么

**基础分（必须完成）**：

- [ ] 项目能正常编译运行
- [ ] 棋盘渲染正确，棋子位置准确
- [ ] 基本走棋规则正确（至少 5 种棋子）
- [ ] 能检测将军状态，阻止送将走法
- [ ] 有悔棋功能

**进阶分（选做）**：

- [ ] 完整的终局判定（将死、困毙、违规）
- [ ] 网络对战功能可用
- [ ] 重复局面判定（长将、长捉）
- [ ] 代码结构清晰，函数命名规范
- [ ] 有自动化测试或手动测试用例文档

**加分项**：

- [ ] AI 对战（任意难度）
- [ ] 棋谱记录与回放
- [ ] 界面美化与音效

---

## 第 20 页 · 结语

**标题**：C++ 能做的，远不止控制台

**三句话总结这门课**：

> **渲染**：数据变了，界面自然跟着变——这是数据驱动的思想。
>
> **规则**：分层设计让复杂系统变得可维护——这是工程化的思想。
>
> **网络**：协议是两端之间的契约——这是系统设计的思想。

**写给大家的话**：

> 象棋规则存在了上千年。
> 我们用 C++ 把它翻译成了计算机能理解的语言。
> 学会这种"翻译"的能力——把现实世界的逻辑，
> 用准确、清晰、可维护的代码表达出来——
> 才是这门课真正想给你们的东西。

---

**感谢大家这一学期的参与**

项目地址：`github.com/Amos-yongxin/ChineseChessServer`

Q & A

---

*文档生成日期：2026-04-28*
