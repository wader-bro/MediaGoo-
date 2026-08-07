' MediaGo — avtoyuklash uchun ko'rinmas ishga tushiruvchi.
' Task Scheduler shu faylni chaqiradi; u botni konsol oynasisiz ishga tushiradi.
'
' MUHIM: bot.py o'zi logs\bot.log ga yozadi (RotatingFileHandler). Shuning uchun
' bu yerda bot.log ga qayta yo'naltirish YO'Q — aks holda fayl ikki tomondan band
' bo'lib, bot "PermissionError: bot.log" bilan darhol qulaydi.
' Konsol chiqishi alohida logs\console.log ga yoziladi.

Option Explicit

Dim shell, fso, root, python, logDir, cmd, consoleLog, startLog
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' tools\ ning yuqorisidagi papka — loyiha ildizi
root = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))

' Python odatda foydalanuvchi profilida; topilmasa PATH dagisi ishlatiladi
python = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\python.exe"
If Not fso.FileExists(python) Then python = "python.exe"

logDir = root & "\logs"
If Not fso.FolderExists(logDir) Then fso.CreateFolder(logDir)
consoleLog = logDir & "\console.log"
startLog = logDir & "\autostart.log"

shell.CurrentDirectory = root
cmd = "cmd /c chcp 65001>nul & """ & python & """ bot.py > """ & consoleLog & """ 2>&1"

' Bot qulasa yoki to'xtasa — 15 soniyadan keyin qayta ishga tushiriladi.
' Vazifa shu skript bilan birga doimo "ishlayapti" holatida turadi;
' MultipleInstances=IgnoreNew tufayli ikkinchi nusxa ochilmaydi.
Dim rc
Do
    Note "bot ishga tushirilmoqda"
    rc = shell.Run(cmd, 0, True)
    Note "bot to'xtadi (kod: " & rc & "), 15 soniyadan keyin qayta urinish"
    WScript.Sleep 15000
Loop

' Ishga tushirish/to'xtash voqealarini qisqa jurnalga yozadi.
Sub Note(msg)
    On Error Resume Next
    Dim f
    ' Jurnal 512 KB dan oshsa — noldan boshlanadi.
    If fso.FileExists(startLog) Then
        If fso.GetFile(startLog).Size > 524288 Then fso.DeleteFile startLog
    End If
    Set f = fso.OpenTextFile(startLog, 8, True)
    f.WriteLine Now & "  " & msg
    f.Close
End Sub
