(vl-load-com)
;; ======================================================================================================================
;; SDS - Chuan hoa cac Dimension tren ban ve theo quy chuan PT-CAD (DIMTXSTY = Arial / Arial-20, BYLAYER, T/A3 2.5/2.0mm)
;; Da nang cap 2026-12-01 (thay the KT/mau 8 cu bang Arial/BYLAYER, co pk:begin/pk:end)
;; ======================================================================================================================
(defun C:SDS ( / htKw scopeKw ss isSmall txtH aszH exeH gapH )
  (pk:begin "SDS"
    '("CMDECHO" "DIMTXSTY" "DIMCLRD" "DIMCLRE" "DIMCLRT" "DIMTXT" "DIMASZ"
      "DIMEXE" "DIMEXO" "DIMGAP" "DIMDEC" "DIMTAD" "DIMTIH" "DIMTOH" "DIMTIX" "DIMTMOVE")
    T nil
  )
  (setvar "CMDECHO" 0)
  (pk:ensure-textstyles)

  (initget "2.5 2.0")
  (setq htKw (getkword "\n[PT-CAD SDS] Chon chieu cao chu Dim [2.5 (Chuan)/2.0 (DA3)] <2.5>: "))
  (if (not htKw) (setq htKw "2.5"))
  (setq isSmall (= htKw "2.0")
        txtH (if isSmall 2.0 2.5)
        aszH (if isSmall 1.25 1.5)
        exeH (if isSmall 0.6 0.8)
        gapH (if isSmall 0.5 0.6)
  )

  (initget "All Select")
  (setq scopeKw (getkword "\n[PT-CAD SDS] Pham vi ap dung [All/Select] <All>: "))
  (if (= scopeKw "Select")
    (setq ss (ssget '((0 . "DIMENSION"))))
    (setq ss (ssget "_X" '((0 . "DIMENSION"))))
  )

  (if ss
    (progn
      (vl-cmdf "_.DIMOVERRIDE"
        "DIMTXSTY" (if isSmall "Arial-20" "Arial")
        "DIMCLRD"  256
        "DIMCLRE"  256
        "DIMCLRT"  3
        "DIMEXE"   exeH
        "DIMEXO"   0.8
        "DIMASZ"   aszH
        "DIMTXT"   txtH
        "DIMGAP"   gapH
        "DIMDEC"   (if (= (getvar "INSUNITS") 6) 2 0)
        "DIMTAD"   1
        "DIMTIH"   0
        "DIMTOH"   0
        "DIMTIX"   0
        "DIMTMOVE" 2
        "" ss ""
      )
      (princ (strcat "\n[PT-CAD SDS] Da chuan hoa " (itoa (sslength ss)) " doi tuong Dimension (Arial, BYLAYER, H=" htKw "mm)."))
    )
    (princ "\n[PT-CAD SDS] Khong co doi tuong Dimension nao duoc chon/tim thay.")
  )
  (pk:end)
  (princ)
)
(princ)
