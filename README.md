# SYSUOS · 操作系统课程助教「小核」

[按章节查找课件和视频](课件/中文修订版/备课目录.md) · [教材与阅读入口](课程资料/教材/来源.md) · [论文导读](课件/中文修订版/论文阅读清单.md) · [高校课程导读](backend/course/reading.tsv)

在对话中追问操作系统概念、查阅引用页，再从知识图谱进入 xv6、rCore 或 Linux 源码。学生可自行注册、保存会话和查看学习轨迹。教师可在自己的课程实例中添加资料、查看问答。建议每门课程使用独立的实例和数据库。

## 界面预览

在问答工作台输入问题，或从课件例题开始。下图展示本地讲解模式，使用临时演示账号。

[![小核问答工作台，包含提问框、学习轨迹和死锁互动例题](docs/screenshots/workspace.png)](docs/screenshots/workspace.png)

### 跟着第 10 章学虚拟内存

从「缺页异常」进入知识图谱，沿着关联节点查看页表、按需分页和写时复制。点击「源码对照」可以并排阅读 xv6 和 Linux 的处理路径。点击下图可查看大图。

| 知识图谱 · 缺页异常 | 源码对照 · xv6 与 Linux |
| --- | --- |
| [![缺页异常的前置知识与进阶主题](docs/screenshots/graph.png)](docs/screenshots/graph.png) | [![xv6 的 vmfault 和 Linux 的 handle_page_fault 源码](docs/screenshots/source.png)](docs/screenshots/source.png) |

在「全部微课」搜索 `FIFO`，播放[页框多一个，缺页次数反而增加？](frontend/course-public/lessons/10d.mp4)。试着在最后一次访问前暂停，预测哪一组会缺页，再用「下一步」核对。

| 微课目录 · 按章浏览或搜索 | 分步播放 · 对照三个与四个页框 |
| --- | --- |
| [![第 10 章微课目录示例](docs/screenshots/catalog.png)](docs/screenshots/catalog.png) | [![先进先出页面置换的贝拉迪异常示例](docs/screenshots/lecture.png)](docs/screenshots/lecture.png) |

### 第 13 章 · 两个描述符会读到相同的字吗？

下载并用浏览器打开[文件描述符实验](frontend/course-public/lessons/file-lab.html)。先用 `dup` 复制描述符，轮流读取两个字，再试试对同一文件分别执行两次 `open`。观察偏移量跟着哪个对象变化。

[![文件描述符与打开文件的偏移量](界面预览/文件描述符实验.jpg)](界面预览/文件描述符实验.jpg)

## 教学资源

[OSTEP 分章导读](课程资料/教材/OSTEP.md) · [启动与信号量](scripts/course-video/启动与信号量.md) · [课堂跟练](scripts/course-video/课堂跟练.md) · [教学复核](scripts/course-video/教学复核.md)

下载整个仓库并解压，双击根目录下的 `动画微课.html` 即可离线观看。请保留 `frontend/course-public/lessons/` 的相对位置。支持按章节筛选、关键词搜索、分段跳转和课堂预测。

- 16 章中文主讲义共 18 份，按课堂放映版分页，保留图表。检索文本与公开讲义页序对应，纯图片页可能没有可检索文字。
- 148 部动画微课共约 3 小时 35 分，配有 84 道定格题、中文字幕、[放映版 PPT](frontend/course-public/lessons/show-course.pptx) 和 [可编辑 PPT](frontend/course-public/lessons/course.pptx)。合订本共 276 页。另有[课堂图解](课件/中文修订版/课堂图解.pdf)、[技术专题与国内系统实例](课件/中文修订版/技术专题与国内系统实例.pdf)和[论文导读](课件/中文修订版/论文导读.pdf)。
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

新实例从空数据库开始，默认保存在 `backend/course/private/`。可通过 `COURSE_DB` 指定仓库外的独立数据库路径。不要提交账号、会话、点击和成长记录、作业、成绩、试卷、教师原件、私有索引、日志或备份。

在隔离的服务器环境中，完成前端构建并复制静态文件后，可在 `backend/course` 执行 `python check-provider.py`，使用临时数据库与模拟响应检查流式输出、上下文和错误回退。完整课程检查 `check.py` 和浏览器检查还依赖额外的课程资料与工具。请勿连接真实教学数据库进行测试。
