# Project 3：Blog and Protected Blog

按课程《项目三—Web开发—Django》第60页完成教材19-1和19-5。项目名为 `Blog`，应用名为 `blogs`。

项目目录：https://github.com/travisyu870-bot/python-project/tree/main/project3

## 启动

使用Python 3.10或更高版本，在本目录运行：

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo --post-date 2026-12-14
python manage.py runserver
```

访问 http://127.0.0.1:8000/ 。虚拟环境也可不激活，直接使用其中的Python执行命令。macOS/Linux激活命令为 `source .venv/bin/activate`。

在空数据库执行上述命令，两篇示例短文的发布日期分别为 2026 年 12 月 14 日 09:00 和 10:30，与报告首页截图一致。省略 `--post-date` 时使用创建时间。该参数只设置新建示例文章的日期，不修改已有文章、后台操作日志或常规发文时间。

以下账号仅用于本地演示。

| 账号 | 身份 | 示例密码 |
| --- | --- | --- |
| course_admin | 超级用户及两篇初始文章的作者 | BlogDemo2026! |
| reader | 用于验证其他用户不能编辑的普通用户 | BlogDemo2026! |

可以通过 `python manage.py seed_demo --password "自选演示密码"` 在新数据库中设置自己的演示密码。已有账号密码不匹配时，该命令报错并保留原密码。也可使用 `python manage.py createsuperuser` 独立创建管理员。

管理站点是 `/admin/`。`seed_demo` 使用启用CSRF检查的Django HTTP客户端，登录真实管理视图并通过添加表单提交两篇示例文章，数据库中保留相应的admin添加日志。再次执行时不会重复添加同名示例。

## 题目要求与实现

| 要求 | 对应实现 |
| --- | --- |
| Blog项目、blogs应用、BlogPost模型 | Blog/、blogs/、blogs/models.py |
| 标题、正文和添加时间 | title、text、date_added |
| 超级用户和管理后台的两篇短文 | admin.py、seed_demo及evidence/demo_setup.json |
| 首页按时间顺序展示全部文章 | 按 `date_added` 从早到晚排列，同一时刻按主键升序排列，访客和登录用户看到相同的文章列表 |
| 独立的发布与编辑表单 | new_post/edit_post视图、独立URL和两个模板，共用内容字段ModelForm |
| 所有文章公开可读 | 首页和详情页无需登录 |
| 登录后才能发布和编辑 | login_required装饰器；登录、注册、POST退出 |
| 仅作者能编辑，先检查归属再处理表单 | get_object_or_404(BlogPost, pk=pk, owner=request.user) 位于绑定表单之前 |

表单只接受title和text，作者由服务器根据request.user填写。公开视图和管理后台都限制修改其他用户的文章。内容输出使用模板默认转义；表单含CSRF令牌；退出使用POST。

## 验证

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test blogs --verbosity 2
python verify_demo.py
```

26 项测试全部通过，完整输出见 [测试记录](evidence/unit_test_tail.txt)。排序测试包含两种情况，一种是文章入库较晚但发布时间较早，另一种是两篇文章的发布时间完全相同。权限测试检查未登录访问、作者修改、伪造作者字段和非作者提交，验证归属不符时表单不会被创建。其余测试覆盖管理站点、注册、退出、表单校验、CSRF 和文本转义。

`verify_demo.py` 在真实本地数据库中使用带CSRF检查的HTTP客户端执行13步流程，记录200/302/404/403响应，并断言被拒绝的请求没有修改正文。其临时文章和会话变更在事务结束时回滚；初始示例文章保留。自定义演示密码时可用环境变量BLOG_DEMO_PASSWORD提供同一个密码。

浏览器验证时，先以 `course_admin` 发布第三篇文章，把标题改为“一次完整的博客功能检查（已更新）”，再切换到 `reader` 阅读同一篇文章。访问它的编辑地址返回 404。报告的首页截图来自仅含两篇示例文章的干净数据库，发布和编辑截图来自另一次表单操作。项目不依赖外部数据集。

## 结构

```text
Blog/                 项目配置和总路由
blogs/                模型、表单、视图、管理站点、迁移、测试和演示命令
templates/            公开页面、账号页面和管理站点样式入口
static/blogs/         黑白页面样式
evidence/             HTTP流程、管理添加日志、测试结果和浏览器截图
report/               学校模板LaTeX源码与引用截图
report.pdf            实验报告
verify_demo.py        可复现的HTTP完整流程检查
requirements.txt      Django版本
```

SQLite数据库在运行migrate时创建，不提交已登录会话或本地数据库。界面使用黑白样式并支持窄屏。静态文件由开发服务器提供；本次浏览器证据为了展示自定义404页，使用了本地 `DJANGO_DEBUG=0` 和 `runserver --insecure`，普通演示直接runserver即可。

## 报告与环境

查看[实验报告](report.pdf)和[LaTeX 源码](report/main.tex)。报告采用课程模板，包含封面、五个正文章节和教师批阅页。截图来自浏览器操作，HTTP 状态来自[验证脚本的运行记录](evidence/http_workflow.json)。

将report目录中的main.tex、.latexmkrc、README.md与figures文件夹上传到Overleaf，选择XeLaTeX编译。Noto Serif CJK SC为模板字体，Overleaf可直接使用；本地fonts目录是可选字体文件，不包含在上传包中。

实际环境：Python 3.10.8、Django 5.2.20、SQLite、Windows。Django 5.2系列支持Python 3.10，参考[官方版本说明](https://docs.djangoproject.com/en/5.2/releases/5.2/)。认证接口参考[官方认证文档](https://docs.djangoproject.com/en/5.2/topics/auth/default/)。
