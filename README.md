# Care Schedule V2.1 — 无访问码 / Public sign-up

1. 先使用旧版导出 CSV 并备份 PostgreSQL；暂停报名。
2. 将本 ZIP 内五个文件覆盖到现有 GitHub 仓库。不要创建新的 Render 服务或数据库。
3. 保留 DATABASE_URL 和强 ADMIN_PASSWORD。ACCESS_CODE 不再使用，部署成功后可删除。
4. Render → Manual Deploy → Deploy latest commit。
5. 打开原网址，无需访问码。使用两个独立浏览器测试报名、本人修改、他人无法修改；管理员登录后可修改全部记录及导出 CSV。

数据库结构及 V2 迁移逻辑保持不变。V2 报名身份继续有效（同一域名及浏览器 Cookie）；V1 旧记录仅管理员可修改。Cookie 清除或更换浏览器后请联系管理员。

网站公开：任何获得链接的人都能查看姓名及报名。noindex 和 robots.txt 仅请求搜索引擎不索引，不是访问保护。没有新增频率限制或活动结束自动关闭功能。管理员可删除异常报名。不要填写敏感信息。

未连接线上 PostgreSQL 或部署线上网站。免费数据库到期前备份。
