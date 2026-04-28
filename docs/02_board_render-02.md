+ # 第2讲课件：从页面渲染切入理解棋盘控件

  

  副标题：从 `qrc`、`.ui` 到 `paintEvent()` 的完整渲染链路

  

  适用对象：已经了解 Qt 工程基本结构，准备进入界面层的同学

  

  建议课时：60 到 90 分钟

  

  ---

  

  ## 第 1 页：课程定位

  

  标题：为什么第2讲先讲页面渲染

  

  本页要点：

  

  - 这一部分离“前端界面”最近，学生感知最直接

  - 代码路径完整，能从资源文件一路讲到屏幕上的棋盘

  - 这一段代码现成可用，适合先讲理解，不急着改功能

  - 学完后，学生能回答一个核心问题：棋盘到底是怎么显示出来的

  

  讲者备注：

  

  - 这节课不要先冲规则判定和 AI。

  - 先帮学生建立“界面是怎样被画出来的”这套心智模型。

  

  ---

  

  ## 第 2 页：本节课要解决的三个问题

  

  标题：带着问题看代码

  

  本页要点：

  

  1. 资源文件是怎么进入程序的？
  2. 棋盘窗口的页面骨架是谁搭出来的？
  3. 棋盘线、棋子、标记是谁画出来的？

  

  讲者备注：

  

  - 建议把这三个问题写在白板上，后面每一页都尽量回应其中一个。

  

  ---

  

  ## 第 3 页：先看总链路

  

  标题：页面渲染主链路

  

  本页要点：

  

  ```text
  
  resources/res.qrc
  
  ​    ↓
  
  CMake AUTORCC 编译资源
  
  ​    ↓
  
  main.cpp 启动 QApplication
  
  ​    ↓
  
  ChooseMainWindow 进入模式选择
  
  ​    ↓
  
  创建 ChessBoard 窗口
  
  ​    ↓
  
  ui->setupUi(this) 搭好静态界面骨架
  
  ​    ↓
  
  ChessBoard::paintEvent() 动态绘制棋盘与棋子
  
  ​    ↓
  
  mouseReleaseEvent() -> update() 触发下一次重绘
  
  ```

  

  讲者备注：

  

  - 这一页是全课导航页，后面所有代码都往这条链路上挂。

  

  ---

  

  ## 第 4 页：什么是 qrc

  

  标题：Qt 的资源系统

  

  本页要点：

  

  - `qrc` 本质上是一个资源清单文件

  - 它把图片、音效等静态资源统一交给 Qt 管理

  - 访问资源时不需要写磁盘绝对路径

  - 程序中统一写成 `:/路径`

  

  本项目例子：

  

  - `:/images/chess.svg`

  - `:/images/b.jpg`

  - `:/images/win.jpg`

  - `qrc:/sound/moveChess.wav`

  

  讲者备注：

  

  - 可以把它类比成前端构建后的静态资源映射表。

  

  ---

  

  ## 第 5 页：项目里的 qrc 长什么样

  

  标题：`resources/res.qrc` 结构解读

  

  本页要点：

  

  ```xml
  
  <RCC>
  
  ​    <qresource prefix="/">
  
  ​        <file>images/chess.svg</file>
  
  ​        <file>images/b.jpg</file>
  
  ​        <file>images/win.jpg</file>
  
  ​        <file>sound/moveChess.wav</file>
  
  ​    </qresource>
  
  </RCC>
  
  ```

  

  讲解重点：

  

  - `prefix="/"` 表示资源根路径

  - `<file>` 写的是相对 `res.qrc` 的资源路径

  - 代码里最终用 `:/images/chess.svg` 或 `qrc:/sound/...` 访问

  

  讲者备注：

  

  - 这里很适合顺手问一句：为什么不直接写 `E:xxximage.jpg`？

  

  ---

  

  ## 第 6 页：qrc 怎么进入构建系统

  

  标题：资源先进入编译，运行时才能被访问

  

  本页要点：

  

  - `CMakeLists.txt` 开启了 `CMAKE_AUTORCC`

  - `resources/res.qrc` 被加入了构建输入

  - 所以 Qt 会在构建时自动处理资源文件

  

  课堂代码：

  

  ```cmake
  
  set(CMAKE_AUTORCC ON)
  
  
  
  set(src_files
  
  ​    ...
  
  ​    resources/res.qrc
  
  )
  
  ```

  

  讲者备注：

  

  - 帮学生建立一个意识：资源文件和源码文件一样，都要进入构建系统。

  

  ---

  

  ## 第 7 页：程序从哪里走到棋盘窗口

  

  标题：`main.cpp` 不画棋盘，它只负责启动

  

  本页要点：

  

  - `main.cpp` 创建 `QApplication`

  - 首先显示的是 `ChooseMainWindow`

  - 菜单页里点击“玩家自己对战”后才会 `new ChessBoard()`

  - 所以真正的棋盘渲染发生在 `ChessBoard`

  

  课堂结论：

  

  - `main.cpp` 解决“程序如何跑起来”

  - `ChooseMainWindow` 解决“进入哪个模式”

  - `ChessBoard` 解决“棋盘如何显示出来”

  

  ---

  

  ## 第 8 页：先看页面骨架

  

  标题：`ChessBoard.ui` 负责静态布局

  

  本页要点：

  

  - 根窗口是 `QMainWindow`

  - 中间用了 `QHBoxLayout`

  - 左右拉伸比例是 `11:3`

  - 左边是 `QLabel label`，作为棋盘显示区域

  - 右边是计时器、按钮、网络面板、违规信息、文本棋谱

  

  讲者备注：

  

  - `.ui` 更像页面结构描述，不是业务逻辑代码。

  

  ---

  

  ## 第 9 页：为什么左边用一个空 QLabel

  

  标题：布局区域和绘图区域是分开的

  

  本页要点：

  

  - `label` 本身不负责画棋盘线和棋子

  - 它更像一个“棋盘占位框”

  - 程序通过它的大小和位置，确定棋盘绘制区域

  - 右侧面板则继续用普通 Qt 控件完成

  

  讲者备注：

  

  - 这个设计很适合教学，因为“布局”和“绘制”被明显拆开了。

  

  ---

  

  ## 第 10 页：构造函数做了什么

  

  标题：`setupUi()` 让界面骨架真正落地

  

  本页要点：

  

  - `init()` 初始化 32 枚棋子与棋局状态

  - `setWindowIcon(QIcon(":/images/chess.svg"))` 使用了 qrc 图标

  - `ui->setupUi(this)` 把 `.ui` 描述变成实际控件对象

  - `ui->label->setAttribute(Qt::WA_TransparentForMouseEvents, true)` 让棋盘区域鼠标穿透

  

  关键理解：

  

  - `.ui` 是描述

  - `setupUi()` 之后控件才真正存在

  

  讲者备注：

  

  - 这页要把“描述文件”和“运行时对象”的区别讲清楚。

  

  ---

  

  ## 第 11 页：棋盘区域如何自适应

  

  标题：`boardTransform()` 负责算绘制基准

  

  本页要点：

  

  - 读取 `ui->label` 的左上角位置和尺寸

  - 在矩形里取最小边，得到一个正方形棋盘区域

  - 输出两个关键值：

  - `origin`：棋盘左上角

  - `side`：棋盘边长

  

  这一步解决的问题：

  

  - 窗口尺寸变化时，棋盘仍然保持正方形

  - 棋盘始终居中落在左侧显示区内

  

  ---

  

  ## 第 12 页：为什么代码里会出现 960

  

  标题：项目内部用了“虚拟棋盘坐标系”

  

  本页要点：

  

  - `paintEvent()` 里先把画家平移到 `boardOrigin`

  - 再按 `boardSide / 960.0` 进行缩放

  - 后续所有绘制逻辑都基于固定的 960 坐标系书写

  

  好处：

  

  - 绘图公式稳定

  - 不需要每次都手工适配不同窗口尺寸

  - 点击时也能反向映射回同一套坐标系

  

  讲者备注：

  

  - 这是本节课最值得学生记住的设计点之一。

  

  ---

  

  ## 第 13 页：真正的渲染入口

  

  标题：`paintEvent()` 决定棋盘画什么、按什么顺序画

  

  本页要点：

  

  1. 调用父类 `QMainWindow::paintEvent(event)`
  2. 计算棋盘区域
  3. 先画左侧大背景
  4. 平移并缩放到虚拟坐标系
  5. 画棋盘底板
  6. 画横线、竖线、九宫斜线
  7. 画星位与“楚河汉界”
  8. 画上一步高亮
  9. 画 32 枚棋子
  10. 更新右侧文本棋谱

  

  讲者备注：

  

  - 强调“绘制顺序本身就是界面结构的一部分”。

  

  ---

  

  ## 第 14 页：棋盘底板怎么画出来

  

  标题：中国象棋棋盘不是一张背景图

  

  本页要点：

  

  - 用 `QLinearGradient` 先画木纹底板

  - 用 `drawRoundedRect()` 画棋盘底座

  - 用 `QPen` 画 10 条横线

  - 用分段竖线画出“楚河汉界”中间断开的结构

  - 再补上九宫格对角线和“楚河汉界”文字

  

  教学价值：

  

  - 学生能看到“规则结构”如何变成几何图形

  - Qt 绘图并不只是画线，而是多种图元组合

  

  ---

  

  ## 第 15 页：星位和棋子是怎么画的

  

  标题：从数据到图形的两个典型小案例

  

  本页要点：

  

  - `drawStarMarks()` 先列出炮位和兵位坐标，再批量画标记

  - `drawChessPieces()` 先根据棋子状态决定是否绘制

  - `center(row, col)` 把棋盘行列坐标换成屏幕中心点

  - 单个棋子由阴影、渐变底色、边框、内环、文字分层组成

  

  可以重点讲的关键词：

  

  - 数据驱动

  - 坐标转换

  - 分层绘制

  

  讲者备注：

  

  - 这一页非常适合配源码截图和运行截图一起讲。

  

  ---

  

  ## 第 16 页：棋子文字和右侧棋谱来自哪里

  

  标题：不是所有显示内容都靠 `QPainter`

  

  本页要点：

  

  - 棋子名称来自 `ChessPieces::getnName()`

  - `drawChessPieces()` 只负责把文字画在圆心

  - 右侧文本棋谱不是手动画的，而是 `QLabel` 显示

  - `drawTextStep()` 本质上就是把 `textStepRecord` 写到 `labelTextStep`

  

  课堂结论：

  

  - 一个页面里可以同时存在“自绘区域”和“普通控件区域”

  

  ---

  

  ## 第 17 页：点击棋盘后发生了什么

  

  标题：输入和渲染形成闭环

  

  本页要点：

  

  ```text
  
  mouseReleaseEvent()
  
  ​    ↓
  
  getRealPoint()
  
  ​    ↓
  
  click()
  
  ​    ↓
  
  isChecked() / getStoneId()
  
  ​    ↓
  
  clickPieces()
  
  ​    ↓
  
  trySelectStone() 或 tryMoveStone()
  
  ​    ↓
  
  update()
  
  ​    ↓
  
  paintEvent()
  
  ```

  

  讲解重点：

  

  - 鼠标拿到的是窗口像素坐标

  - 程序先把它映射回虚拟棋盘坐标

  - 状态变化后调用 `update()`，于是界面重新绘制

  

  ---

  

  ## 第 18 页：收束与课堂安排

  

  标题：这一讲真正教会学生的是什么

  

  本页要点：

  

  - `qrc` 解决资源打包与访问

  - `.ui` 解决页面结构与布局

  - `setupUi()` 把描述文件变成运行时控件

  - `paintEvent()` 负责自定义绘制

  - 坐标变换连接了“窗口大小”和“逻辑棋盘”

  - 鼠标事件与 `update()` 组成交互闭环

  

  建议课堂顺序：

  

  1. 先展示程序界面
  2. 打开 `resources/res.qrc`
  3. 打开 `ChessBoard.ui`
  4. 打开 `ChessBoard.cpp` 构造函数
  5. 讲 `boardTransform()` 和 `paintEvent()`
  6. 最后讲点击链路与重绘

  

  课后思考题：

  

  1. 为什么棋盘区域要先取最小边形成正方形？
  2. 为什么 `label` 要设置鼠标穿透？
  3. 为什么点击时要先做坐标反向映射？

  

  ---

  

  ## 附录：本节课建议配合展示的文件

  

  - `resources/res.qrc`

  - `CMakeLists.txt`

  - `main.cpp`

  - `ChooseMainWindow.cpp`

  - `ChessBoard.ui`

  - `ChessBoard.h`

  - `ChessBoard.cpp`

  - `ChessPieces.h`

  - `ChessPieces.cpp`
