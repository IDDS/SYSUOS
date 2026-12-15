# SYSUOS · 操作系统课程助教「小核」

[按章节查找课件和视频](课件/中文修订版/备课目录.md) · [教材与阅读入口](课程资料/教材/来源.md) · [论文导读](课件/中文修订版/论文阅读清单.md) · [高校课程导读](backend/course/reading.tsv)

在对话中追问操作系统概念、查阅引用页，再从知识图谱进入 xv6、rCore 或 Linux 源码。学生可自行注册、保存会话和查看学习轨迹。教师可在自己的课程实例中添加资料、查看问答。建议每门课程使用独立的实例和数据库。

## 界面预览

点击工作台的芯片直接进入 Hello World 系统调用微课，也可以在提问框中切换答疑、解题和自测。下图使用模拟账号和模型状态。[查看手机首页](docs/screenshots/mobile-chat.jpg)

[![小核问答工作台，包含提问框、学习轨迹和死锁互动例题](docs/screenshots/course-chat.jpg)](docs/screenshots/course-chat.jpg)

### 实验智能体

学生登录后点击顶部「实验」，编辑 `main.S`，点击「模拟运行」，在「执行轨迹」中点击任意一步可定位到源代码。试着把 `li a2, 11` 改为 `li a2, 5`，观察输出如何从 `Hello, OS!` 变成 `Hello`。手机端通过「代码」和「智能体」切换。

[![实验智能体与系统调用教学模拟](docs/screenshots/lab.jpg)](docs/screenshots/lab.jpg)

[手机端实验](docs/screenshots/lab-mobile.jpg) · [教师查阅实验记录](docs/screenshots/lab-teacher.jpg)，截图使用模拟账号与模拟回复。

实验智能体沿用课程模型和 HelloBoss 流式会话组件。服务器在模型调用前按登录账号保存受理的 Prompt 原文、代码和模拟记录，同一轮关联回复。教师可在「学生问答 → 实验」筛选记录，展开查看当时的文件与输出。未发送的草稿和单独点击「模拟运行」的代码不会写入问答库。再次进入时载入最近一次未隐藏的实验提问所附代码，其他修改请先下载保存。

首个实验使用[受限教学模拟器](backend/course/lab_agent.py)，只演示部分 RV64 指令和 Linux 的 `write`、`exit` 接口。每次最多 128 步、4096 字节输出。模型给出的单个完整汇编文件通过模拟后，可由学生确认替换或撤回。模拟通过仅表示程序能在该子集中运行至退出。当前不连接真实主机、集群或 Codex 服务。

### 教师查阅与参与统计

教师进入「学生问答 → 排名统计」，可按问答总量、提问轮次、学生作答轮次或活跃天数查看全班排名。点学生账号查看该生的提问、作答、助教回复及来源。可筛选暂无问答或有未完成回答的学生。按账号搜索或筛选时保留全班名次。

下图为 120 个模拟学生账号的演示。[手机端排名](docs/screenshots/roster-mobile.jpg) · [按学生查阅问答](docs/screenshots/roster-view.jpg)

[![教师端问答排名和参与统计](docs/screenshots/roster.jpg)](docs/screenshots/roster.jpg)

### 跟着第 10 章学虚拟内存

从「缺页异常」进入知识图谱，沿着关联节点查看页表、按需分页和写时复制。点击「源码对照」可以并排阅读 xv6 和 Linux 的处理路径。点击下图可查看大图。

| 知识图谱 · 缺页异常 | 源码对照 · xv6 与 Linux |
| --- | --- |
| [![缺页异常的前置知识与进阶主题](docs/screenshots/graph.png)](docs/screenshots/graph.png) | [![xv6 的 vmfault 和 Linux 的 handle_page_fault 源码](docs/screenshots/source.png)](docs/screenshots/source.png) |

在「全部微课」搜索 `FIFO`，播放[页框多一个，缺页次数反而增加？](frontend/course-public/lessons/10d.mp4)。试着在最后一次访问前暂停，预测哪一组会缺页，再用「下一步」核对。

| 微课目录 · 按章浏览或搜索 | 分步播放 · 对照三个与四个页框 |
| --- | --- |
| [![第 10 章微课目录示例](docs/screenshots/catalog.png)](docs/screenshots/catalog.png) | [![先进先出页面置换的贝拉迪异常示例](docs/screenshots/lecture.png)](docs/screenshots/lecture.png) |

### 第 7 章 · 谁能再走一步？

第 7 章的[信号量调度实验](frontend/course-public/lessons/pv-lab.html)支持手动调度、逐步回退和自动演示。打开「满槽与死锁」，点「定格预测」再走一步，观察两个线程分别在等什么。切换到「先等空位」，再看消费者发布的空位许可去了哪里。[课堂跟练](scripts/course-video/课堂跟练.md#第-7-章-信号量调度实验) · [实验截图](界面预览/信号量调度实验.jpg)

### 第 7 章 · 谁先读到新版？

[读者与写者实验](frontend/course-public/lessons/readers-lab.html)用一份课程笔记记录每个人读到的版本。选「写者在等待」，点「定格预测」，再展开「并排复盘」。同样让甲先读、丙请求写入、乙最后到达，比较两种规则下乙读到的版本。[课堂跟练](scripts/course-video/课堂跟练.md#第-7-章-读者与写者实验) · [实验截图](界面预览/读者与写者实验.jpg)

### 第 7 章 · 通知之后，谁拿到数据？

在[条件变量实验](frontend/course-public/lessons/condition-lab.html)中，先点「定格预测」，再比较 `if` 与 `while` 在同一次唤醒后的执行结果。切到「通知叫错了人」，看只通知一名等待者时，共用队列和分开排队会叫醒谁。点击执行记录可以回到该步之前，重新安排线程。[课堂跟练](scripts/course-video/课堂跟练.md#第-7-章-条件变量实验) · [共用队列截图](界面预览/条件变量实验.jpg)

### 第 8 章 · 五个人，五根筷子

第 8 章的[哲学家就餐实验](frontend/course-public/lessons/dining-lab.html)把每个人手中的筷号和等待关系画在同一张圆桌上。选择「都先拿左筷」，点「定格预测」，再走一步，看最后一条箭头如何闭合。换成「最多四人入场」或「先拿小号筷」，观察谁能拿到 5 号筷。[课堂跟练](scripts/course-video/课堂跟练.md#第-8-章-哲学家就餐实验) · [等待环截图](界面预览/哲学家就餐实验.jpg)

### 第 13 章 · 两个描述符会读到相同的字吗？

下载并用浏览器打开[文件描述符实验](frontend/course-public/lessons/file-lab.html)。先用 `dup` 复制描述符，轮流读取两个字，再试试对同一文件分别执行两次 `open`。观察偏移量跟着哪个对象变化。

[![文件描述符与打开文件的偏移量](界面预览/文件描述符实验.jpg)](界面预览/文件描述符实验.jpg)

## 教学资源

[Hello World! 从一行命令到终端显示](frontend/course-public/lessons/01v.mp4)用 40 步跟踪同一次 Linux 运行。打开[逐步播放器](动画微课.html#01v)，在 04:02 查看系统调用的参数，或在[第 28 步](动画微课.html#01v-quiz)预测写入完成后屏幕是否已经刷新。[实测记录与复现命令](scripts/course-video/HelloWorld.md) · [11 页讲义](frontend/course-public/lessons/hello.pptx) · [投影 PDF](frontend/course-public/lessons/hello.pdf)

在「全部微课」中搜索 `strace`，用「系统调用」面板逐条定格，或从[第 27 步](动画微课.html#01v-step27)查看寄存器。选中 `wait4` 后点击「对照」，在父进程发起等待和取回退出状态之间切换。[六组课堂对照](scripts/course-video/HelloWorld.md#动手对照两条记录)共用同一份[追踪面板](frontend/course-public/lessons/hello-trace.js)。离线使用时保留 HTML 与素材目录的相对位置。

[![Hello World 系统调用追踪与视频同步](界面预览/HelloWorld调用追踪.jpg)](动画微课.html#01v-step12)

[知识图谱](界面预览/操作系统知识图谱.json)含 133 个知识点和 287 条关系，82 个知识点可查看源码。在图谱中搜索 Hello World、ELF 装入、动态链接、系统调用约定、伪终端或进程回收，点视频按钮进入对应段落。

[核心微课 · 全 48 讲](动画微课.html#core)每章三部，均有中文旁白、字幕和定格题。第三讲另附改变条件后的课堂追问和参考答案。打开「全部微课」后选择「核心微课」，或按章节浏览。第 4 步暂停预测，接着用第 5、6 步验证。查看[分章视频目录](scripts/course-video/核心微课.md)和[分章跟练与教师答案](scripts/course-video/课堂跟练.md)。

[核心微课增补册](frontend/course-public/lessons/core.pptx)共 113 页，另附[投影 PDF](frontend/course-public/lessons/core.pdf)。每章分册含三组预测与复盘及一页系统实例。

[OSTEP 分章导读](课程资料/教材/OSTEP.md) · [启动与信号量](scripts/course-video/启动与信号量.md) · [课堂跟练](scripts/course-video/课堂跟练.md) · [教学复核](scripts/course-video/教学复核.md)

下载整个仓库并解压，双击根目录下的 `动画微课.html` 即可离线观看。请保留 `frontend/course-public/lessons/` 的相对位置。支持按章节筛选、关键词搜索、分段跳转和课堂预测。

- 16 章中文主讲义共 18 份，按课堂放映版分页，保留图表。检索文本与公开讲义页序对应，纯图片页可能没有可检索文字。
- 197 部动画微课共约 4 小时 23 分，配有 133 道定格题、中文字幕、[放映版 PPT](frontend/course-public/lessons/show-course.pptx) 和 [可编辑 PPT](frontend/course-public/lessons/course.pptx)。合订本共 276 页。另有[课堂图解](课件/中文修订版/课堂图解.pdf)、[技术专题与国内系统实例](课件/中文修订版/技术专题与国内系统实例.pdf)和[论文导读](课件/中文修订版/论文导读.pdf)。
- [论文扩展书目](课件/中文修订版/扩展文献.csv)含 84,055 条题录。[全文入口与版本说明](课程资料/论文/来源.md)列出 893 篇论文的来源。教材、论文按原站提供的方式访问，仓库不附受限全文。
- [内核源码与上游许可](frontend/course-public/code/NOTICE.txt) · [公开竞赛项目](frontend/src/features/course/competitions.tsv) · [知识点](frontend/src/features/course/knowledge.tsv)

## 在独立服务器上启动

以下命令从仓库根目录执行，使用 Python 3.12 和 Node.js 18.19 的环境验证。为避免日志记录请求参数，启动示例关闭访问日志。外部访问时请在服务前配置 HTTPS、可信代理和注册访问范围。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/course/requirements.txt
(cd frontend && npm ci && npm run typecheck && npm run build)
mkdir -p backend/course/dist
cp -R frontend/dist/. backend/course/dist/
cd backend/course
python accounts.py
python -m uvicorn app:app --port 8000 --no-access-log
```

首次需要教师账号时执行 `python accounts.py`，在终端交互输入。后续启动可跳过该步。浏览器打开服务器本机的 [课程首页](http://localhost:8000/)。前端开发可在另一个终端进入 `frontend` 后执行 `npm run dev`，开发服务器将 API 请求转发至 8000 端口。

### 检索和模型

默认使用 `backend/course/lecture_text.json.gz` 和高校导读离线检索。已有独立授权资料索引 `pages.json` 时会优先读取该索引。扩展教材和论文全文检索依赖另行准备的授权文件。可选导入工具按需使用 pypdfium2、Beautiful Soup 和 PyMuPDF。

需要在线生成时，由服务端进程通过密钥管理服务注入 `DEEPSEEK_API_KEY`，或同时设置 `MODEL_NAME`、`MODEL_CHAT_URL`（完整 HTTPS 地址）和 `MODEL_API_KEY`。请勿将凭据放进代码、前端或仓库文件。启用云端模型前，请确认可以将问题、相关上下文和引用片段发送给相应服务。

### 数据边界与检查

服务器对每个账号已受理的提问和作答先保存问题，再更新同一轮的回答。停止或断线后，历史对话可查看已保存的部分回答。未完成的内容不进入下一次模型上下文。教师能查阅本课程的学生问答，包括学生已隐藏的对话。学生问答不会自动加入知识库。

默认近半年，可切换近 7 天、近 30 天或全部时间。按北京时间统计，活跃天数按有问答的日期去重。问答总量等于提问加学生作答，包含重新生成和已隐藏的轮次。参与率和人均轮次均以本课程全部学生账号为分母。数值相同并列，下一名按实际位置计算，零值不排名。排名仅供教师了解参与情况，不计算成绩。「未完成」含生成中和已中断的回答，点击刷新可更新状态。「无匹配资料」仅统计已完成且引用列表为空的回答。

新实例从空数据库开始，默认保存在 `backend/course/private/`。可通过 `COURSE_DB` 指定仓库外的独立数据库路径。不要提交账号、会话、点击和成长记录、作业、成绩、试卷、教师原件、私有索引、日志或备份。

在隔离的服务器环境中，完成前端构建并复制静态文件后，可在 `backend/course` 执行 `python check-provider.py`，使用临时数据库与模拟响应检查流式输出、上下文和错误回退。完整课程检查 `check.py` 和浏览器检查还依赖额外的课程资料与工具。请勿连接真实教学数据库进行测试。
