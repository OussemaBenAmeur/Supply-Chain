Attribute VB_Name = "SupplyChainReporting"
Option Explicit

Private Function DataFolder(ByVal folder As String) As String
    If Len(folder) = 0 Then folder = ThisWorkbook.Path
    If Right(folder, 1) <> Application.PathSeparator Then folder = folder & Application.PathSeparator
    DataFolder = folder
End Function

Private Sub LoadCSV(ByVal path As String, ByVal targetName As String)
    Dim source As Workbook, target As Worksheet
    If Len(Dir(path)) = 0 Then Err.Raise vbObjectError + 1, , "Missing report source: " & path
    Set target = ThisWorkbook.Worksheets(targetName)
    Workbooks.OpenText Filename:=path, DataType:=xlDelimited, Comma:=True, Local:=False
    Set source = ActiveWorkbook
    target.Cells.Clear
    source.Worksheets(1).UsedRange.Copy target.Range("A1")
    source.Close SaveChanges:=False
    target.Rows(1).Font.Bold = True
    target.UsedRange.Columns.AutoFit
End Sub

Public Sub ImportOperationalData(Optional ByVal folder As String = "")
    LoadCSV DataFolder(folder) & "orders.csv", "Orders"
    HighlightOrders
End Sub

Public Sub HighlightOrders()
    Dim ws As Worksheet, lastRow As Long, r As Long, statusCol As Variant, dueCol As Variant, priorityCol As Variant
    Dim rawDate As String, dueDate As Date
    Set ws = ThisWorkbook.Worksheets("Orders")
    statusCol = Application.Match("status", ws.Rows(1), 0)
    dueCol = Application.Match("expected_date", ws.Rows(1), 0)
    priorityCol = Application.Match("priority", ws.Rows(1), 0)
    If IsError(statusCol) Or IsError(dueCol) Or IsError(priorityCol) Then Err.Raise vbObjectError + 2, , "Missing required order columns"
    lastRow = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row
    For r = 2 To lastRow
        ws.Rows(r).Interior.ColorIndex = xlNone
        If ws.Cells(r, priorityCol).Value = "Critical" Then ws.Rows(r).Interior.Color = RGB(255, 244, 205)
        rawDate = CStr(ws.Cells(r, dueCol).Value)
        If ws.Cells(r, statusCol).Value <> "Delivered" Then
            If rawDate Like "####-##-##*" Then
                dueDate = DateSerial(CInt(Left(rawDate, 4)), CInt(Mid(rawDate, 6, 2)), CInt(Mid(rawDate, 9, 2)))
                If dueDate < Date Then ws.Rows(r).Interior.Color = RGB(255, 221, 210)
            ElseIf IsDate(rawDate) Then
                If CDate(rawDate) < Date Then ws.Rows(r).Interior.Color = RGB(255, 221, 210)
            End If
        End If
    Next r
End Sub

Public Sub RefreshKPIs(Optional ByVal folder As String = "")
    LoadCSV DataFolder(folder) & "kpis.csv", "KPIs"
End Sub

Public Sub WeeklyReport(Optional ByVal folder As String = "")
    Dim root As String
    root = DataFolder(folder)
    ImportOperationalData root
    RefreshKPIs root
    With ThisWorkbook.Worksheets("KPIs").PageSetup
        .Orientation = xlPortrait
        .Zoom = False
        .FitToPagesWide = 1
        .FitToPagesTall = 1
    End With
    ThisWorkbook.Worksheets("KPIs").ExportAsFixedFormat Type:=xlTypePDF, Filename:=root & "Weekly-" & Format(Date, "yyyy-mm-dd") & ".pdf"
    ThisWorkbook.Save
End Sub
