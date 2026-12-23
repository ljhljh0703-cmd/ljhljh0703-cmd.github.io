' 수출신고서 초안 작성과 대조. 규칙은 '규칙' 시트의 코드(A1~B25)와 같다.
Option Explicit

' 송장
Dim hNo As String, hBuyer As String, hDest As String, hInco As String, hCur As String, hFree As String
Dim hFr As Double, hIns As Double, hTot As Double, fxRate As Double
Dim nI As Long, iR(300) As Long, iM(300) As String, iNm(300) As String, iB(300) As String, iU(300) As String, iO(300) As String
Dim iQ(300) As Double, iP(300) As Double, iA(300) As Double
' 포장명세서
Dim kNo As String, kBox As Double, kPal As Double, kNw As Double, kGw As Double
Dim nP As Long, pR(300) As Long, pM(300) As String, pU(300) As String, pQ(300) As Double, pB(300) As Double, pN(300) As Double, pG(300) As Double
' ERP 출고
Dim nE As Long, eR(300) As Long, eM(300) As String, eN(300) As String, eU(300) As String, eH(300) As String, eO(300) As String, eD(300) As String
Dim eQ(300) As Double, eC(300) As Double, eRy(300) As Double, eS(300) As Double, eL(300) As Double, eG(300) As Double, eW(300) As Double
' 자재별 합
Dim nM As Long, mM(300) As String, mR(300) As Long, mN(300) As String, mB(300) As String, mU(300) As String, mO(300) As String, mEp(300) As Long, mK(300) As String
Dim mQ(300) As Double, mP(300) As Double, mA(300) As Double, mBQ(300) As Double, mBU(300) As String, mNw(300) As Double, mBx(300) As Double, mPk(300) As Long
' 찾은 것
Dim nF As Long, fC(2000) As String, fS(2000) As String, fA(2000) As String, fW(2000) As String, fT(2000) As String, fP(2000) As Double

' ---------- 단추 ----------
Sub FillDraft()
    LoadDocs
    WriteDraft
    RunCheck
    If LanCount() > 100 Then Sheets("시작").Range("C15").Value = "란이 100개를 넘어 채우지 않음. 신고서를 나눌 것"
End Sub

Function LanCount() As Long
    Dim i As Long, j As Long, k As Long
    For i = 1 To nM
        k = 0
        For j = 1 To i - 1
            If mK(j) = mK(i) Then k = 1
        Next j
        If k = 0 Then LanCount = LanCount + 1
    Next i
End Function

Sub CheckAll()
    LoadDocs
    RunCheck
End Sub

Sub Confirm()
    Dim i As Long, miss As Long, w As Object, who As String
    LoadDocs
    RunCheck
    who = T(Sheets("시작").Range("C14").Value)
    Set w = Sheets("확인할 곳")
    For i = 1 To IIf(nF > 300, 300, nF)
        If T(w.Cells(3 + i, 9).Value) = "" Then miss = miss + 1
    Next i
    If T(Sheets("신고서").Range("A19").Value) = "" Or T(Sheets("신고서 행").Range("C4").Value) = "" Then
        ClearSend
        Sheets("시작").Range("C15").Value = "막힘: 신고서가 비어 있음"
        Exit Sub
    End If
    If nF > 300 Then
        ClearSend
        Sheets("시작").Range("C15").Value = "막힘: 확인할 곳이 300을 넘음. 서류를 먼저 고칠 것"
        Exit Sub
    End If
    If miss > 0 Or who = "" Then
        ClearSend
        Sheets("시작").Range("C15").Value = "막힘: 이유가 빈 곳 " & miss & IIf(who = "", ", 확인자 이름 없음", "")
        Exit Sub
    End If
    WriteSend who
    Sheets("시작").Range("C15").Value = "전달용 시트를 만들었습니다"
End Sub

' ---------- 도구 ----------
Function T(v As Variant) As String
    If IsError(v) Then
        T = "#"
    ElseIf IsEmpty(v) Then
        T = ""
    Else
        T = Trim(Replace(Replace(Replace(Replace(CStr(v), ChrW(160), " "), ChrW(13), " "), ChrW(10), " "), ChrW(9), " "))
    End If
End Function

Function IsNum(v As Variant) As Boolean
    Dim s As String, i As Long
    IsNum = False
    If IsError(v) Then Exit Function
    If IsEmpty(v) Then Exit Function
    If VarType(v) <> 8 Then IsNum = IsNumeric(v): Exit Function
    s = Replace(Replace(CStr(v), ",", ""), " ", "")
    If s = "" Then Exit Function
    For i = 1 To Len(s)
        If InStr("0123456789.-", Mid(s, i, 1)) = 0 Then Exit Function
    Next i
    IsNum = IsNumeric(s)
End Function

Function N(v As Variant) As Double
    N = 0
    If Not IsNum(v) Then Exit Function
    If VarType(v) = 8 Then
        N = Val(Replace(Replace(CStr(v), ",", ""), " ", ""))
    Else
        N = CDbl(v)
    End If
End Function

Function Code(m As String) As String
    Code = Replace(UCase(m), " ", "")
End Function

Function Unit(u As String) As String
    Dim x As String
    x = Replace(Replace(UCase(u), " ", ""), ".", "")
    Select Case x
        Case "YDS", "YARD", "YARDS": x = "YD"
        Case "MTR", "MTS": x = "M"
        Case "PC", "EA", "PCE": x = "PCS"
        Case "DOZ", "DZN": x = "DZ"
        Case "GROSS", "GR": x = "GRS"
        Case "KGS": x = "KG"
        Case "CONE", "CNE": x = "CON"
    End Select
    Unit = x
End Function

Function KnownUnit(u As String) As Boolean
    KnownUnit = (InStr(",YD,M,PCS,DZ,GRS,KG,CON,", "," & u & ",") > 0)
End Function

Function IsC(x As String) As Boolean
    IsC = (x = "CFR" Or x = "CPT" Or x = "CIF" Or x = "CIP")
End Function

Function OffKrw() As Double
    OffKrw = 0
    If IsC(hInco) Then OffKrw = (hFr + hIns) * fxRate
End Function

Function Rnd2(x As Double, d As Long) As Double
    Dim k As Double
    k = 10 ^ d
    If x >= 0 Then
        Rnd2 = Int(x * k + 0.5 + 0.0000001) / k
    Else
        Rnd2 = -Int(-x * k + 0.5 + 0.0000001) / k
    End If
End Function

Function Cut(x As Double) As Double
    Cut = Int(x + 0.000001)
End Function

Function S4(x As Double) As String
    Dim s As String
    s = Format(x, "0.0000")
    Do While Right(s, 1) = "0"
        s = Left(s, Len(s) - 1)
    Loop
    If Right(s, 1) = "." Or Right(s, 1) = "," Then s = Left(s, Len(s) - 1)
    S4 = s
End Function

Function Near(a As Double, b As Double, tol As Double) As Boolean
    Near = (Abs(a - b) <= tol + 0.000000001)
End Function

Function Big(a As Double, b As Double) As Boolean
    Dim x As Double, y As Double
    x = Abs(a): y = Abs(b)
    Big = False
    If x > 0 And y > 0 Then
        If x < y Then
            Big = (y / x >= 100 - 0.000000001)
        Else
            Big = (x / y >= 100 - 0.000000001)
        End If
    End If
End Function

Function UBase(u As String) As String
    Select Case u
        Case "YD", "M": UBase = "M"
        Case "PCS", "DZ", "GRS": UBase = "PCS"
        Case Else: UBase = u
    End Select
End Function

Function UMul(u As String) As Double
    Select Case u
        Case "YD": UMul = 0.9144
        Case "DZ": UMul = 12
        Case "GRS": UMul = 144
        Case Else: UMul = 1
    End Select
End Function

Function Brand(b As String) As String
    Brand = UCase(Replace(b, " ", ""))
    If Brand = "" Then Brand = "NO"
End Function

Function HsClean(s As String) As String
    HsClean = Replace(Replace(s, ".", ""), "-", "")
End Function

Function Pt(c As String) As Double
    Select Case c
        Case "A15", "B24": Pt = 0
        Case "B4": Pt = 18
        Case "A1", "B5": Pt = 10
        Case "A7", "A8", "A9", "A12", "A14", "B3", "B13", "B14", "B15", "B16", "B17", "B18", "B20", "B21": Pt = 1
        Case Else: Pt = 5
    End Select
End Function

Sub Add(c As String, sh As String, cell As String, who As String, msg As String, a As Double, b As Double)
    If nF >= 2000 Then Exit Sub
    nF = nF + 1
    fC(nF) = c: fS(nF) = sh: fA(nF) = cell: fW(nF) = who: fT(nF) = msg
    If Big(a, b) Then
        fP(nF) = 50
    Else
        fP(nF) = Pt(c)
    End If
End Sub

Function FindM(m As String) As Long
    Dim i As Long
    FindM = 0
    For i = 1 To nM
        If mM(i) = m Then FindM = i: Exit Function
    Next i
End Function

' ---------- 서류 읽기 ----------
Sub LoadDocs()
    Dim v As Variant, r As Long, i As Long, j As Long, k As Long, h As Variant
    h = Sheets("송장").Range("B3:B12").Value
    hNo = T(h(1, 1)): hBuyer = T(h(3, 1)): hDest = UCase(T(h(4, 1))): hInco = UCase(T(h(5, 1))): hCur = UCase(T(h(6, 1)))
    hFr = N(h(7, 1)): hIns = N(h(8, 1)): hFree = UCase(T(h(9, 1))): hTot = N(h(10, 1))
    v = Sheets("송장").Range("A15:I314").Value
    nI = 0
    For r = 1 To 300
        If T(v(r, 2)) <> "" Then
            nI = nI + 1
            iR(nI) = r + 14: iM(nI) = Code(T(v(r, 2))): iNm(nI) = T(v(r, 3)): iB(nI) = T(v(r, 4)): iQ(nI) = N(v(r, 5))
            iU(nI) = Unit(T(v(r, 6))): iP(nI) = N(v(r, 7)): iA(nI) = N(v(r, 8)): iO(nI) = UCase(T(v(r, 9)))
        End If
    Next r
    h = Sheets("포장명세서").Range("B3:B7").Value
    kNo = T(h(1, 1)): kBox = N(h(2, 1)): kPal = N(h(3, 1)): kNw = N(h(4, 1)): kGw = N(h(5, 1))
    v = Sheets("포장명세서").Range("A10:F309").Value
    nP = 0
    For r = 1 To 300
        If T(v(r, 1)) <> "" Then
            nP = nP + 1
            pR(nP) = r + 9: pM(nP) = Code(T(v(r, 1))): pQ(nP) = N(v(r, 2)): pU(nP) = Unit(T(v(r, 3))): pB(nP) = N(v(r, 4)): pN(nP) = N(v(r, 5)): pG(nP) = N(v(r, 6))
        End If
    Next r
    v = Sheets("ERP 출고").Range("A4:N303").Value
    nE = 0
    For r = 1 To 300
        If T(v(r, 2)) <> "" Then
            nE = nE + 1
            eR(nE) = r + 3: eM(nE) = Code(T(v(r, 2))): eN(nE) = T(v(r, 3)): eQ(nE) = N(v(r, 4)): eU(nE) = Unit(T(v(r, 5))): eH(nE) = HsClean(T(v(r, 6))): eO(nE) = UCase(T(v(r, 7)))
            eC(nE) = N(v(r, 8)): eS(nE) = N(v(r, 9)): eRy(nE) = N(v(r, 10)): eL(nE) = N(v(r, 11)): eD(nE) = T(v(r, 12)): eG(nE) = N(v(r, 13)): eW(nE) = N(v(r, 14))
        End If
    Next r
    v = Sheets("환율").Range("A3:B22").Value
    fxRate = 0
    For r = 1 To 20
        If T(v(r, 1)) <> "" And UCase(T(v(r, 1))) = hCur Then fxRate = N(v(r, 2))
    Next r
    ' 자재별로 모은다
    nM = 0
    For i = 1 To nI
        j = FindM(iM(i))
        If j = 0 Then
            nM = nM + 1: j = nM
            mM(j) = iM(i): mR(j) = iR(i): mN(j) = iNm(i): mB(j) = Brand(iB(i)): mU(j) = iU(i): mO(j) = iO(i): mP(j) = iP(i)
            mQ(j) = 0: mA(j) = 0: mBQ(j) = 0: mEp(j) = 0: mNw(j) = 0: mBx(j) = 0: mPk(j) = 0
            For k = nE To 1 Step -1
                If eM(k) = iM(i) Then mEp(j) = k
            Next k
            For k = nP To 1 Step -1
                If pM(k) = iM(i) Then mPk(j) = k
            Next k
            For k = 1 To nP
                If pM(k) = iM(i) Then mNw(j) = mNw(j) + pN(k): mBx(j) = mBx(j) + pB(k)
            Next k
        End If
        mBU(j) = UBase(iU(i)): mBQ(j) = mBQ(j) + iQ(i) * UMul(iU(i)): mA(j) = mA(j) + iA(i)
        If iU(i) = mU(j) Then
            mQ(j) = mQ(j) + iQ(i)
        Else
            mQ(j) = mQ(j) + iQ(i) * UMul(iU(i)) / UMul(mU(j))
        End If
    Next i
    For j = 1 To nM
        If mEp(j) > 0 Then
            mK(j) = eH(mEp(j)) & ChrW(1) & eN(mEp(j)) & ChrW(1) & mB(j) & ChrW(1) & mO(j)
        Else
            mK(j) = ChrW(1) & mN(j) & ChrW(1) & mB(j) & ChrW(1) & mO(j)
        End If
    Next j
End Sub

Function KeyPart(k As String, n As Long) As String
    Dim a As Variant
    a = Split(k, ChrW(1))
    KeyPart = a(n)
End Function

Function SumA() As Double
    Dim i As Long
    For i = 1 To nM: SumA = SumA + mA(i): Next i
End Function

Function LanKrw(am As Double) As Double
    Dim tot As Double, off As Double
    tot = SumA()
    off = OffKrw()
    If tot <> 0 Then
        LanKrw = Cut(am * fxRate - off * am / tot)
    Else
        LanKrw = Cut(am * fxRate)
    End If
End Function

' ---------- 신고서 채우기 ----------
Sub WriteDraft()
    Dim w As Object, x As Object, nL As Long, L(300) As String, i As Long, j As Long, k As Long, r As Long
    Dim am As Double, nw As Double, bx As Double, krw As Double, sk As Double, gw As Double, sb As Double
    Set w = Sheets("신고서"): Set x = Sheets("신고서 행")
    w.Range("B3:B16").ClearContents
    w.Range("A19:H118").ClearContents
    x.Range("A4:H303").ClearContents
    nL = 0
    For i = 1 To nM
        k = 0
        For j = 1 To nL
            If L(j) = mK(i) Then k = j
        Next j
        If k = 0 Then nL = nL + 1: L(nL) = mK(i)
    Next i
    r = 3
    If nL > 100 Then
        Exit Sub
    End If
    For j = 1 To nL
        am = 0: nw = 0: bx = 0: k = 0
        For i = 1 To nM
            If mK(i) = L(j) Then
                k = k + 1: r = r + 1
                am = am + mA(i): nw = nw + mNw(i): bx = bx + mBx(i)
                x.Cells(r, 1).Value = j: x.Cells(r, 2).Value = k: x.Cells(r, 3).Value = mM(i): x.Cells(r, 4).Value = mN(i)
                x.Cells(r, 5).Value = Rnd2(mQ(i), 4): x.Cells(r, 6).Value = mU(i): x.Cells(r, 7).Value = Rnd2(mP(i), 6): x.Cells(r, 8).Value = Rnd2(mA(i), 4)
            End If
        Next i
        krw = LanKrw(am): sk = sk + krw
        w.Cells(18 + j, 1).Value = j: w.Cells(18 + j, 2).Value = KeyPart(L(j), 0): w.Cells(18 + j, 3).Value = KeyPart(L(j), 1): w.Cells(18 + j, 4).Value = KeyPart(L(j), 2)
        w.Cells(18 + j, 5).Value = Rnd2(nw, 1): w.Cells(18 + j, 6).Value = krw: w.Cells(18 + j, 7).Value = KeyPart(L(j), 3): w.Cells(18 + j, 8).Value = bx
    Next j
    For i = 1 To nP: gw = gw + pG(i): sb = sb + pB(i): Next i
    w.Range("B3").Value = hNo: w.Range("B4").Value = hBuyer: w.Range("B5").Value = hDest
    w.Range("B6").Value = IIf(hFree = "Y", "29", "11"): w.Range("B7").Value = IIf(hFree = "Y", "PT", "TT")
    w.Range("B8").Value = hInco: w.Range("B9").Value = hCur: w.Range("B10").Value = Rnd2(SumA(), 2): w.Range("B11").Value = fxRate
    w.Range("B12").Value = Cut(hFr * fxRate): w.Range("B13").Value = Cut(hIns * fxRate): w.Range("B14").Value = sk
    w.Range("B15").Value = Rnd2(gw, 1): w.Range("B16").Value = sb
End Sub

' ---------- 규칙 ----------
Function HsWhy(e As Long) As String
    Dim h As String, k As String, d As String, i As Long, mm As Double
    h = eH(e): HsWhy = ""
    If Len(h) <> 10 Then HsWhy = "10자리 숫자가 아님": Exit Function
    For i = 1 To 10
        If InStr("0123456789", Mid(h, i, 1)) = 0 Then HsWhy = "10자리 숫자가 아님": Exit Function
    Next i
    If Left(h, 4) <> "6004" And Left(h, 4) <> "6006" Then Exit Function
    mm = eS(e) + eL(e)
    If eC(e) + mm + eRy(e) <= 0 Then Exit Function
    If Not Near(eC(e) + mm + eRy(e), 100, 0.5) Then HsWhy = "혼용률 합이 100%가 아님": Exit Function
    If eL(e) >= 5 Then
        If Left(h, 4) <> "6004" Then HsWhy = "탄성사 5% 이상은 6004호"
        Exit Function
    End If
    If Left(h, 4) = "6004" Then HsWhy = "탄성사 5% 미만은 6006호": Exit Function
    k = ""
    If eC(e) > mm + eRy(e) Then
        k = "2"
    ElseIf eC(e) < mm + eRy(e) Then
        If mm > eRy(e) Then k = "3"
        If mm < eRy(e) Then k = "4"
    End If
    If k <> "" And Mid(h, 5, 1) <> k Then
        If k = "2" Then HsWhy = "가장 많은 섬유가 면이면 6006.2"
        If k = "3" Then HsWhy = "가장 많은 섬유가 합성섬유면 6006.3"
        If k = "4" Then HsWhy = "가장 많은 섬유가 재생섬유면 6006.4"
        Exit Function
    End If
    Select Case eD(e)
        Case "표백": d = "1"
        Case "염색": d = "2"
        Case "색사": d = "3"
        Case "날염": d = "4"
    End Select
    If d <> "" Then
        If Mid(h, 6, 1) <> d Then HsWhy = "가공이 " & eD(e) & "이면 여섯째 자리가 " & d
    End If
End Function

Sub CheckInput(sh As String, r0 As Long, kc As Long, c1 As Long, c2 As Long, c3 As Long, c4 As Long)
    Dim v As Variant, r As Long, i As Long, c As Long, m As String, a As String, more As Boolean
    v = Sheets(sh).Range("A" & r0 & ":I" & (r0 + 499)).Value
    For r = 1 To 500
        m = Code(T(v(r, kc)))
        If m <> "" Then
            If r > 300 Then
                more = True
            Else
                For i = 1 To 4
                    c = c1
                    If i = 2 Then c = c2
                    If i = 3 Then c = c3
                    If i = 4 Then c = c4
                    If c > 0 Then
                        a = Mid("ABCDEFGH", c, 1) & (r0 + r - 1)
                        If T(v(r, c)) <> "" And Not IsNum(v(r, c)) Then
                            Add "A15", sh, a, m, "숫자가 아님 " & T(v(r, c)), 0, 0
                        ElseIf i = 1 And N(v(r, c)) <= 0 Then
                            Add "A15", sh, a, m, "수량이 0 이하", 0, 0
                        End If
                    End If
                Next i
            End If
        End If
    Next r
    If more Then Add "A15", sh, Mid("AB", kc, 1) & (r0 + 300), "자료", "300줄을 넘어 뒤쪽을 읽지 않음", 0, 0
End Sub

Sub CheckDocs()
    Dim i As Long, j As Long, q As Double, s As Double, k As Double, g As Double, bs As Double
    Dim cnt As Long, same As Boolean, su As Boolean, first As Long, w As String, sh As Long
    CheckInput "송장", 15, 2, 5, 7, 8, 0
    CheckInput "포장명세서", 10, 1, 2, 4, 5, 6
    CheckInput "ERP 출고", 4, 2, 4, 0, 0, 0
    If hFree <> "Y" And hFree <> "N" Then Add "A15", "송장", "B11", "무상 여부", "Y나 N이 아님 " & hFree, 0, 0
    For i = 1 To nI
        j = FindM(iM(i))
        If Brand(iB(i)) <> mB(j) Then Add "A15", "송장", "D" & iR(i), iM(i), "한 자재에 상표가 둘", 0, 0
        If iO(i) <> mO(j) Then Add "A15", "송장", "I" & iR(i), iM(i), "한 자재에 원산지가 둘", 0, 0
    Next i
    For i = 1 To nI
        If Not KnownUnit(iU(i)) Then Add "A15", "송장", "F" & iR(i), iM(i), "모르는 단위 " & iU(i), 0, 0
    Next i
    For i = 1 To nP
        If Not KnownUnit(pU(i)) Then Add "A15", "포장명세서", "C" & pR(i), pM(i), "모르는 단위 " & pU(i), 0, 0
    Next i
    For i = 1 To nE
        If Not KnownUnit(eU(i)) Then Add "A15", "ERP 출고", "E" & eR(i), eM(i), "모르는 단위 " & eU(i), 0, 0
    Next i
    For i = 1 To nM
        If mPk(i) = 0 Then Add "A1", "송장", "B" & mR(i), mM(i), "포장명세서에 없음", 0, 0
        If mEp(i) = 0 Then Add "A1", "송장", "B" & mR(i), mM(i), "ERP 출고에 없음", 0, 0
    Next i
    For j = 1 To nP
        If FindM(pM(j)) = 0 Then Add "A1", "포장명세서", "A" & pR(j), pM(j), "송장에 없음", 0, 0
    Next j
    For j = 1 To nE
        If FindM(eM(j)) = 0 Then Add "A1", "ERP 출고", "B" & eR(j), eM(j), "송장에 없음", 0, 0
    Next j
    For i = 1 To nM
        For sh = 1 To 2
            q = 0: cnt = 0: same = True: su = True: first = 0
            If sh = 1 Then
                For j = 1 To nP
                    If pM(j) = mM(i) Then
                        cnt = cnt + 1: If first = 0 Then first = pR(j)
                        q = q + pQ(j) * UMul(pU(j))
                        If UBase(pU(j)) <> mBU(i) Then same = False
                        If pU(j) <> mU(i) Then su = False
                    End If
                Next j
            Else
                For j = 1 To nE
                    If eM(j) = mM(i) Then
                        cnt = cnt + 1: If first = 0 Then first = eR(j)
                        q = q + eQ(j) * UMul(eU(j))
                        If UBase(eU(j)) <> mBU(i) Then same = False
                        If eU(j) <> mU(i) Then su = False
                    End If
                Next j
            End If
            If cnt > 0 Then
                w = IIf(sh = 1, "포장명세서", "ERP 출고")
                k = IIf(su, 0, mBQ(i) * 0.001)
                g = 1
                If su Then g = UMul(mU(i))
                If Not same Then
                    Add "A2", w, IIf(sh = 1, "B", "D") & first, mM(i), "단위가 송장과 다름", 0, 0
                ElseIf Not Near(q, mBQ(i), k) Then
                    Add "A2", w, IIf(sh = 1, "B", "D") & first, mM(i), "송장 " & S4(Rnd2(mBQ(i) / g, 2)) & " / " & w & " " & S4(Rnd2(q / g, 2)) & " " & IIf(su, mU(i), mBU(i)), q, mBQ(i)
                End If
            End If
        Next sh
    Next i
    For i = 1 To nI
        q = iQ(i) * iP(i)
        If iA(i) <= 0 Then
            Add "A10", "송장", "H" & iR(i), iM(i), "금액이 비었거나 0", 0, 0
        ElseIf Not Near(Rnd2(q, 2), iA(i), 0.011) Then
            Add "A3", "송장", "H" & iR(i), iM(i), "계산 " & S4(Rnd2(q, 2)) & " / 송장 " & S4(iA(i)), q, iA(i)
        End If
        j = FindM(iM(i))
        If Not Near(iP(i), mP(j), 0) Then Add "A13", "송장", "G" & iR(i), iM(i), "단가 " & S4(mP(j)) & " / " & S4(iP(i)), iP(i), mP(j)
        s = s + iA(i)
    Next i
    If Not Near(s, hTot, 0.011) Then Add "A4", "송장", "B12", "합계", "줄 합계 " & S4(Rnd2(s, 2)) & " / 총금액 " & S4(hTot), s, hTot
    For i = 1 To nI
        first = 0
        For j = nE To 1 Step -1
            If eM(j) = iM(i) And eO(j) <> iO(i) Then first = j
        Next j
        If first > 0 Then Add "A5", "송장", "I" & iR(i), iM(i), "송장 " & iO(i) & " / ERP " & eO(first), 0, 0
    Next i
    For i = 1 To nM
        j = mEp(i)
        If j > 0 Then
            For first = 1 To nE
                If eM(first) = mM(i) Then
                    w = HsWhy(first)
                    If w = "" And eH(first) <> eH(j) Then w = "같은 자재의 세번이 둘"
                    If w <> "" Then Add "A6", "ERP 출고", "F" & eR(first), mM(i), w, 0, 0
                End If
            Next first
            If eG(j) > 0 And eW(j) > 0 And mPk(i) > 0 And mBU(i) = "M" Then
                k = mBQ(i) * eW(j) * 0.0254 * eG(j) / 1000
                If Not Near(mNw(i), k, k * 0.1) Then Add "A7", "포장명세서", "E" & pR(mPk(i)), mM(i), "계산 " & S4(Rnd2(k, 1)) & " / 포장명세서 " & S4(Rnd2(mNw(i), 1)) & " KG", mNw(i), k
            End If
        End If
    Next i
    s = 0: g = 0: bs = 0
    For j = 1 To nP
        If pG(j) < pN(j) - 0.000000001 Then Add "A8", "포장명세서", "F" & pR(j), pM(j), "총중량 " & S4(pG(j)) & " < 순중량 " & S4(pN(j)), 0, 0
        s = s + pN(j): g = g + pG(j): bs = bs + pB(j)
    Next j
    If Not Near(g, kGw, 0.051) Then Add "A8", "포장명세서", "B7", "총중량 합계", "줄 합계 " & S4(Rnd2(g, 1)) & " / 적힌 값 " & S4(kGw), g, kGw
    If Not Near(s, kNw, 0.051) Then Add "A8", "포장명세서", "B6", "순중량 합계", "줄 합계 " & S4(Rnd2(s, 1)) & " / 적힌 값 " & S4(kNw), s, kNw
    If Not Near(bs, kBox, 0) Then Add "A9", "포장명세서", "B4", "포장개수 합계", "줄 합계 " & S4(bs) & " / 적힌 값 " & S4(kBox) & IIf(kBox = kPal, " (팔레트 수와 같음)", ""), bs, kBox
    If hInco = "" Or InStr(",EXW,FAS,FCA,FOB,CFR,CIF,CPT,CIP,DAP,DPU,DDP,", "," & hInco & ",") = 0 Then Add "A11", "송장", "B7", "인도조건", "없는 부호 " & hInco, 0, 0
    If fxRate <= 0 Then Add "A11", "송장", "B8", "통화", "환율표에 없음 " & hCur, 0, 0
    Select Case hInco
        Case "FOB"
            If hFr + hIns > 0 Then Add "A12", "송장", "B9", "운임, 보험료", "FOB인데 운임이나 보험료가 있음", 0, 0
        Case "CFR", "CPT", "CIF", "CIP"
            If hFr <= 0 Then Add "A12", "송장", "B9", "운임", hInco & "인데 운임이 없음", 0, 0
            If (hInco = "CIF" Or hInco = "CIP") And hIns <= 0 Then Add "A12", "송장", "B10", "보험료", hInco & "인데 보험료가 없음", 0, 0
        Case "EXW", "FAS", "FCA", "DAP", "DPU", "DDP"
            Add "A12", "송장", "B7", "인도조건", hInco & "는 FOB로 환산할 비용을 관세사와 확인", 0, 0
    End Select
    If kNo <> hNo Then Add "A14", "포장명세서", "B3", "송장번호", "송장 " & hNo & " / 포장명세서 " & kNo, 0, 0
End Sub

Sub CheckDec()
    Dim v As Variant, a As Variant, r As Variant, i As Long, j As Long, c As Long, k As Long, nr As Long, w As String, x As String, y As String
    Dim seen(300) As Boolean, inL(300) As Boolean, sk As Double, gw As Double, sb As Double, am As Double, nw As Double, bx As Double, z As Double
    Dim head As String, mix As String, hs As Boolean, nmOk As Boolean, br As Boolean, og As Boolean, used As String, p As Long, m As Long
    v = Sheets("신고서").Range("B3:B16").Value
    a = Sheets("신고서").Range("A19:H118").Value
    r = Sheets("신고서 행").Range("A4:H303").Value
    k = 0
    For i = 1 To 100: If T(a(i, 1)) <> "" Then k = k + 1
    Next i
    For i = 1 To 300: If T(r(i, 3)) <> "" Then k = k + 1
    Next i
    If k = 0 Then Exit Sub
    For i = 1 To nP: gw = gw + pG(i): sb = sb + pB(i): Next i
    gw = Rnd2(gw, 1)
    If T(v(1, 1)) <> hNo Then Add "B16", "신고서", "B3", "송품장부호", "송장 " & hNo & " / 신고서 " & T(v(1, 1)), 0, 0
    If UCase(T(v(2, 1))) <> UCase(hBuyer) Then Add "B23", "신고서", "B4", "구매자", "송장 " & hBuyer & " / 신고서 " & T(v(2, 1)), 0, 0
    If UCase(T(v(3, 1))) <> hDest Then Add "B1", "신고서", "B5", "목적국", "송장 " & hDest & " / 신고서 " & T(v(3, 1)), 0, 0
    x = IIf(hFree = "Y", "29", "11")
    If T(v(4, 1)) <> x Then Add "B2", "신고서", "B6", "거래구분", "서류로는 " & x & " / 신고서 " & T(v(4, 1)), 0, 0
    y = UCase(T(v(5, 1)))
    If (hFree = "Y") <> (y = "PT" Or y = "GN") Then Add "B3", "신고서", "B7", "결제방법", "무상 여부 " & hFree & " / 신고서 " & T(v(5, 1)), 0, 0
    If UCase(T(v(6, 1))) <> hInco Or UCase(T(v(7, 1))) <> hCur Then Add "B22", "신고서", "B8", "인도조건, 통화", "송장 " & hInco & " " & hCur & " / 신고서 " & T(v(6, 1)) & " " & T(v(7, 1)), 0, 0
    z = Rnd2(SumA(), 2)
    If Not Near(N(v(8, 1)), z, 0.011) Then Add "B22", "신고서", "B10", "결제금액", "송장 " & S4(z) & " / 신고서 " & S4(N(v(8, 1))), N(v(8, 1)), z
    z = Cut(hFr * fxRate)
    If Not Near(N(v(10, 1)), z, 1) Then Add "B20", "신고서", "B12", "운임", "서류로는 " & S4(z) & " / 신고서 " & S4(N(v(10, 1))), 0, z
    z = Cut(hIns * fxRate)
    If Not Near(N(v(11, 1)), z, 1) Then Add "B21", "신고서", "B13", "보험료", "서류로는 " & S4(z) & " / 신고서 " & S4(N(v(11, 1))), 0, z
    If Not Near(N(v(13, 1)), gw, 0.051) Then Add "B17", "신고서", "B15", "총중량", "서류로는 " & S4(gw) & " / 신고서 " & S4(N(v(13, 1))), N(v(13, 1)), gw
    If Not Near(N(v(14, 1)), sb, 0) Then Add "B18", "신고서", "B16", "총포장개수", "서류로는 " & S4(sb) & " / 신고서 " & S4(N(v(14, 1))), 0, sb
    If Not Near(N(v(9, 1)), fxRate, 0.005) Then Add "B24", "신고서", "B11", "환율", "환율표 " & S4(fxRate) & " / 신고서 " & S4(N(v(9, 1))), 0, 0
    For i = 1 To 100
        If T(a(i, 1)) <> "" Then sk = sk + N(a(i, 6))
    Next i
    z = 0: c = 0
    For i = 1 To nM
        k = 0
        For j = 1 To i - 1
            If mK(j) = mK(i) Then k = 1
        Next j
        If k = 0 Then
            am = 0
            For j = 1 To nM
                If mK(j) = mK(i) Then am = am + mA(j)
            Next j
            z = z + LanKrw(am)
        End If
    Next i
    For i = 1 To 100
        If T(a(i, 1)) <> "" Then c = c + 1
    Next i
    If Not Near(N(v(12, 1)), sk, 1) Then
        Add "B19", "신고서", "B14", "총신고가격", "란 합계 " & S4(sk) & " / 신고서 " & S4(N(v(12, 1))), N(v(12, 1)), sk
    ElseIf Not Near(N(v(12, 1)), z, c + nM) Then
        Add "B19", "신고서", "B14", "총신고가격", "서류로는 " & S4(z) & " / 신고서 " & S4(N(v(12, 1))), N(v(12, 1)), z
    End If
    ' 행
    For i = 1 To 300
        x = Code(T(r(i, 3)))
        If x <> "" Then
            j = FindM(x): w = T(r(i, 1)) & "란 " & x
            If j > 0 Then
                If seen(j) Then j = 0
            End If
            If j = 0 Then
                Add "B5", "신고서 행", "C" & (i + 3), w, "송장에 없거나 두 번 적힘", 0, 0
            Else
                seen(j) = True
                c = 0
                For k = 1 To 100
                    If T(a(k, 1)) <> "" And T(a(k, 1)) = T(r(i, 1)) Then c = 1
                Next k
                If c = 0 Then Add "B4", "신고서 행", "A" & (i + 3), w, "란 표에 없는 란", 0, 0
                If UCase(T(r(i, 4))) <> UCase(mN(j)) Then Add "B25", "신고서 행", "D" & (i + 3), w, "송장 " & mN(j) & " / 신고서 " & T(r(i, 4)), 0, 0
                y = Unit(T(r(i, 6)))
                If y <> mU(j) Or Not Near(N(r(i, 5)), mQ(j), 0.0001) Then Add "B6", "신고서 행", "E" & (i + 3), w, "송장 " & S4(mQ(j)) & " " & mU(j) & " / 신고서 " & S4(N(r(i, 5))) & " " & y, N(r(i, 5)), mQ(j)
                If Not Near(N(r(i, 7)), mP(j), 0.000001) Then Add "B7", "신고서 행", "G" & (i + 3), w, "송장 " & S4(mP(j)) & " / 신고서 " & S4(N(r(i, 7))), N(r(i, 7)), mP(j)
                If Not Near(N(r(i, 8)), mA(j), 0.011) Then Add "B8", "신고서 행", "H" & (i + 3), w, "송장 " & S4(mA(j)) & " / 신고서 " & S4(N(r(i, 8))), N(r(i, 8)), mA(j)
            End If
        End If
    Next i
    For j = 1 To nM
        If Not seen(j) Then Add "B5", "송장", "B" & mR(j), mM(j), "신고서에 없음", 0, 0
    Next j
    ' 란
    used = ChrW(2)
    For i = 1 To 100
        x = T(a(i, 1))
        If x <> "" Then
            For j = 1 To nM: inL(j) = False: Next j
            nr = 0: c = 0: head = "": mix = "": w = x & "란"
            am = 0: nw = 0: bx = 0: hs = False: nmOk = False: br = False: og = False
            For k = 1 To 300
                If T(r(k, 3)) <> "" And T(r(k, 1)) = x Then
                    nr = nr + 1
                    j = FindM(Code(T(r(k, 3))))
                    If j > 0 Then
                        If Not inL(j) Then
                            inL(j) = True: c = c + 1
                            If c = 1 Then head = mK(j)
                            If mK(j) <> head And mix = "" Then mix = mM(j)
                            am = am + mA(j): nw = nw + mNw(j): bx = bx + mBx(j)
                            If HsClean(T(a(i, 2))) = KeyPart(mK(j), 0) Then hs = True
                            If UCase(T(a(i, 3))) = UCase(KeyPart(mK(j), 1)) Then nmOk = True
                            If UCase(T(a(i, 4))) = KeyPart(mK(j), 2) Then br = True
                            If UCase(T(a(i, 7))) = KeyPart(mK(j), 3) Then og = True
                        End If
                    End If
                End If
            Next k
            If c = 0 Then
                If nr = 0 Then Add "B4", "신고서", "A" & (i + 18), w, "행이 없는 란", 0, 0
            Else
                p = InStr(used, ChrW(2) & head & ChrW(3))
                If mix <> "" Then
                    Add "B4", "신고서", "A" & (i + 18), w, "나눠야 할 자재가 한 란에 있음: " & mix, 0, 0
                ElseIf p > 0 Then
                    m = p + Len(head) + 2
                    Add "B4", "신고서", "A" & (i + 18), w, Mid(used, m, InStr(m, used, ChrW(2)) - m) & "란과 합쳐야 함", 0, 0
                Else
                    used = used & head & ChrW(3) & x & ChrW(2)
                End If
                If Not hs Then Add "B9", "신고서", "B" & (i + 18), w, "ERP " & KeyPart(head, 0) & " / 신고서 " & HsClean(T(a(i, 2))), 0, 0
                If Not nmOk Then Add "B10", "신고서", "C" & (i + 18), w, "ERP " & KeyPart(head, 1) & " / 신고서 " & T(a(i, 3)), 0, 0
                If Not br Then Add "B11", "신고서", "D" & (i + 18), w, "송장 " & KeyPart(head, 2) & " / 신고서 " & IIf(T(a(i, 4)) = "", "빈칸", T(a(i, 4))), 0, 0
                If Not og Then Add "B12", "신고서", "G" & (i + 18), w, "송장 " & KeyPart(head, 3) & " / 신고서 " & UCase(T(a(i, 7))), 0, 0
                nw = Rnd2(nw, 1): z = LanKrw(am)
                If Not Near(N(a(i, 5)), nw, 0.051) Then Add "B13", "신고서", "E" & (i + 18), w, "포장명세서 " & S4(nw) & " / 신고서 " & S4(N(a(i, 5))), N(a(i, 5)), nw
                If Not Near(N(a(i, 6)), z, 1) Then Add "B14", "신고서", "F" & (i + 18), w, "계산 " & S4(z) & " / 신고서 " & S4(N(a(i, 6))), N(a(i, 6)), z
                If Not Near(N(a(i, 8)), bx, 0) Then Add "B15", "신고서", "H" & (i + 18), w, "포장명세서 " & S4(bx) & " / 신고서 " & S4(N(a(i, 8))), 0, 0
            End If
        End If
    Next i
End Sub

Function LanOf(i As Long) As String
    ' 그 칸이 속한 란 번호. 공통 항목이면 빈 글자
    LanOf = ""
    If fS(i) = "신고서 행" Then
        LanOf = Left(fW(i), InStr(fW(i), "란") - 1)
    ElseIf fS(i) = "신고서" Then
        If Val(Mid(fA(i), 2)) >= 19 Then LanOf = Left(fW(i), InStr(fW(i), "란") - 1)
    End If
End Function

Function Score() As Double
    ' 고시 제8조: 같은 칸은 한 번, 결제금액이나 운임 때문에 바뀐 2란 이하 신고가격은 빼고, 란마다 72점, 한 건 500점까지
    Dim i As Long, j As Long, top(2000) As Boolean, pay As Boolean, s As Double, first As Boolean, l(2000) As String, tot As Double
    For i = 1 To nF
        If fC(i) = "A4" Or fC(i) = "A12" Or fC(i) = "B20" Or fC(i) = "B21" Or fC(i) = "B22" Then pay = True
        l(i) = LanOf(i)
    Next i
    For i = 1 To nF
        top(i) = Not (pay And fC(i) = "B14" And fA(i) <> "F19")
        For j = 1 To nF
            If j <> i And fS(j) = fS(i) And fA(j) = fA(i) Then
                If fP(j) > fP(i) Or (fP(j) = fP(i) And j < i) Then top(i) = False
            End If
        Next j
        If top(i) And l(i) = "" Then tot = tot + fP(i)
    Next i
    For i = 1 To nF
        first = (l(i) <> "")
        For j = 1 To i - 1
            If l(j) = l(i) Then first = False
        Next j
        If first Then
            s = 0
            For j = i To nF
                If top(j) And l(j) = l(i) Then s = s + fP(j)
            Next j
            If s > 72 Then s = 72
            tot = tot + s
        End If
    Next i
    If tot > 500 Then tot = 500
    Score = tot
End Function

' ---------- 결과 쓰기 ----------
Sub RunCheck()
    Dim i As Long, j As Long, nO As Long, w As Object, old As Variant, key(300) As String, why(300) As String, rl As Variant
    nF = 0
    CheckDocs
    CheckDec
    ClearColor
    Set w = Sheets("확인할 곳")
    old = w.Range("A4:I303").Value
    For i = 1 To 300
        If T(old(i, 9)) <> "" Then nO = nO + 1: key(nO) = T(old(i, 2)) & T(old(i, 5)) & T(old(i, 6)) & T(old(i, 8)): why(nO) = T(old(i, 9))
    Next i
    w.Range("A4:I303").ClearContents
    rl = Sheets("규칙").Range("A4:C43").Value
    For i = 1 To nF
        If i <= 300 Then
            w.Cells(3 + i, 1).Value = i: w.Cells(3 + i, 2).Value = fC(i): w.Cells(3 + i, 3).Value = fP(i)
            For j = 1 To 40
                If T(rl(j, 1)) = fC(i) Then w.Cells(3 + i, 4).Value = T(rl(j, 2)) & " " & T(rl(j, 3))
            Next j
            w.Cells(3 + i, 5).Value = fS(i): w.Cells(3 + i, 6).Value = fA(i): w.Cells(3 + i, 7).Value = fW(i): w.Cells(3 + i, 8).Value = fT(i)
            For j = 1 To nO
                If key(j) = fC(i) & fS(i) & fA(i) & fT(i) Then w.Cells(3 + i, 9).Value = why(j)
            Next j
        End If
        Sheets(fS(i)).Range(fA(i)).Interior.Color = RGB(255, 199, 178)
    Next i
    ClearSend
    With Sheets("시작")
        .Range("C11").Value = nF
        .Range("C12").Value = Score()
        .Range("C15").Value = ""
    End With
End Sub

Sub ClearColor()
    Sheets("송장").Range("B3:B12").Interior.Color = RGB(255, 253, 244)
    Sheets("송장").Range("A15:I314").Interior.Color = RGB(255, 253, 244)
    Sheets("포장명세서").Range("B3:B7").Interior.Color = RGB(255, 253, 244)
    Sheets("포장명세서").Range("A10:F309").Interior.Color = RGB(255, 253, 244)
    Sheets("ERP 출고").Range("A4:N303").Interior.Color = RGB(255, 253, 244)
    Sheets("신고서").Range("B3:B16").Interior.Color = RGB(255, 255, 255)
    Sheets("신고서").Range("A19:H118").Interior.Color = RGB(255, 255, 255)
    Sheets("신고서 행").Range("A4:H303").Interior.Color = RGB(255, 255, 255)
End Sub

Sub ClearSend()
    Sheets("전달용").Range("A3:H903").ClearContents
End Sub

Sub WriteSend(who As String)
    Dim w As Object, v As Variant, i As Long, r As Long
    Set w = Sheets("전달용")
    w.Range("A3").Value = "확인자": w.Range("B3").Value = who
    w.Range("A4").Value = "그대로 둔 곳": w.Range("B4").Value = nF
    v = Sheets("신고서").Range("A3:B16").Value
    For i = 1 To 14
        w.Cells(5 + i, 1).Value = v(i, 1): w.Cells(5 + i, 2).Value = v(i, 2)
    Next i
    w.Range("A21:H121").Value = Sheets("신고서").Range("A18:H118").Value
    r = 21
    Do While T(w.Cells(r, 1).Value) <> "" And r < 122: r = r + 1: Loop
    r = r + 1
    v = Sheets("신고서 행").Range("A3:H303").Value
    For i = 1 To 301
        If T(v(i, 3)) <> "" And r <= 903 Then
            w.Range(w.Cells(r, 1), w.Cells(r, 8)).Value = Sheets("신고서 행").Range("A" & (i + 2) & ":H" & (i + 2)).Value
            r = r + 1
        End If
    Next i
End Sub
