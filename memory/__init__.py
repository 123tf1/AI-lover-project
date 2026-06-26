# 记忆层:协调 session_state(内存)与文件存储(filestore),对 app 层暴露会话的创建/切换/保存接口。
# __init__ 故意留空:memory 作为包只需要让 session.py 可被 import,无需在此再导出或初始化什么。
