# 南风手记 · Django Blog

Python 程序设计小项目 3，覆盖 19-1 Blog 和 19-5 Protected Blog。首页公开展示所有文章全文，按发布时间从早到晚排序，同一时刻按主键升序。注册后自动登录，每位作者只能修改自己的文章。

## 本地运行

实测 Windows、Python 3.14.0、Django 5.2.20、SQLite。以下命令在 PowerShell 中执行，无需激活虚拟环境。

```powershell
git clone https://github.com/594510wuyilin/python-project-3.git
cd python-project-3
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

打开 http://127.0.0.1:8000/ 。首次使用时首页为空，不依赖外部数据。按 Ctrl+C 停止服务。macOS/Linux 可将虚拟环境解释器路径换为 .venv/bin/python。

## 复现实验

1. 创建超级用户时取名 editor，自行设置密码。在 /admin/ 登录，进入“博文”，添加《文山湖的早晨》和《雨后的图书馆》。后台自动记录当前作者。
2. 退出后台，在首页注册 lin。点击“写文章”，发布《傍晚的操场》，正文填“绕操场走了两圈。”。点击该文的“编辑”，把“两圈”改成“三圈”并保存，首页仍有三篇。
3. 在全新数据库中，以 lin 打开 /posts/1/edit/ 应返回 403。退出后可以看到三篇全文，访问 /posts/new/ 或编辑地址会跳转登录。
4. 若只需加载截图中的三篇成品，可在**全新数据库**创建 editor 超级用户、注册 lin 后跳过手动发文，执行 `.\.venv\Scripts\python.exe manage.py loaddata sample_posts`。样例按用户名关联，含固定主键，请勿在已有文章的库中导入。

## 结构与权限

| 路径 | 职责 |
| --- | --- |
| manage.py、Blog/ | 命令入口、项目设置、总路由及服务入口 |
| blogs/models.py、migrations/ | BlogPost 的标题、正文、创建时间、作者外键和建表迁移 |
| blogs/urls.py、views.py | 首页、注册、登录、退出、新建与编辑。编辑先查对象和作者，再处理表单 |
| blogs/forms.py、admin.py | 表单只接受标题和正文。后台也按作者限制修改，禁用博文删除 |
| blogs/templates/、blogs/static/ | 页面模板、403 提示和响应式样式 |
| blogs/fixtures/sample_posts.json | 三篇样例文章，不含账户或密码 |
| blogs/tests.py | 权限、排序、认证、表单与后台测试 |

## 验证

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test -v 2
```

测试使用独立数据库。重点检查他人 GET 和 POST 均返回 403、表单未实例化、原文不变，以及伪造作者字段无效。

共 18 项测试，均在 blogs/tests.py 中。按报告复核时可在上面的 test 命令后追加测试名，例如 blogs.tests.BlogTests.test_public_order_and_tie。

| 复核内容 | 测试方法 |
| --- | --- |
| 后建文章提前一天，比较主键顺序与首页顺序，再令时间相同 | BlogTests.test_public_order_and_tie |
| 非作者 GET、POST 均在表单构造前被拒绝 | BlogTests.test_denied_before_form_binding |
| 空库、120 字标题、无效编辑后原文保留 | BlogTests.test_empty_home、test_title_at_limit、test_invalid_edit_preserves_post |
| 先建 lin 再建 editor，恢复三篇样例，检查作者、编辑链接、403 提示及退出后的全文 | SamplePostsTests.test_restore_samples、test_edit_links_and_denial |
| GET 请求退出返回 405，登录状态保持不变 | BlogTests.test_logout_rejects_get |
| DEBUG 开启和关闭时，非作者均收到 403 并看到自定义提示页 | BlogTests.test_permission_page_in_both_debug_modes |
| 新建和编辑时提交空 POST，表单已绑定并提示必填，数据库不变 | BlogTests.test_empty_post_binds_create_and_edit_forms |
| 访客打开编辑页，登录后按 next 返回原文章并回填正文 | BlogTests.test_login_returns_to_requested_edit_page |

项目仅用于本地实验。调试模式和开发密钥不适合公网部署。数据库、账号与密码不入库。已有本地账号可用 `python manage.py changepassword editor`（使用上述虚拟环境解释器）重设密码。
