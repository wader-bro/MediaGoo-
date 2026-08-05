' MediaGo — avtoyuklash uchun ko'rinmas ishga tushiruvchi.
' Task Scheduler shu faylni chaqiradi; u botni konsol oynasisiz ishga tushiradi
' va butun chiqishni logs\bot.log ga yozadi.

Option Explicit

Dim shell, fso, root, python, logDir, cmd
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' tools\ ning yuqorisidagi papka — loyiha ildizi
root = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))

' Python odatda foydalanuvchi profilida; topilmasa PATH dagisi ishlatiladi
python = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\python.exe"
If Not fso.FileExists(python) Then python = "python.exe"

logDir = root & "\logs"
If Not fso.FolderExists(logDir) Then fso.CreateFolder(logDir)

shell.CurrentDirectory = root
cmd = "cmd /c chcp 65001>nul & """ & python & """ bot.py >> """ & logDir & "\bot.log"" 2>&1"

' 0 = oyna ko'rsatilmasin, True = bot tugaguncha kutilsin.
' Kutish shart: shunda vazifa bot bilan birga "ishlayapti" holatida turadi va
' bot qulasa Task Scheduler uni qayta ishga tushira oladi.
Dim rc
rc = shell.Run(cmd, 0, True)
WScript.Quit rc
