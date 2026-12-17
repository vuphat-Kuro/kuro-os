(vl-load-com)
;; ======================================================================================================================
;; 005_VV,VZ,VZZ,VA,VS,VD,VF,VB,VC.lsp - Cac lenh hieu chinh VIEWPORT theo PT-CAD (GN-VPORT-NP)
;; Da chuan hoa theo 000_PKTTC_Runtime.lsp & PT-CAD STANDARD (2026-12-01)
;; ======================================================================================================================

;; VV - Tao khung Viewport tren Layer chuan GN-VPORT-NP (No-Plot)
(defun C:VV ( / vpLayer )
  ;; MVIEW khong chay duoc o tab Model (truoc day lenh treo cho Esc): nhac chuyen Layout nhu VA/VS
  (if (PK005:in-layout)
    (progn
      (pk:begin "VV" '("CLAYER" "CMDECHO") T nil)
      (setq vpLayer (pk:layer-for "VPORT"))
      (setvar "CLAYER" vpLayer)
      (command "_.MVIEW" pause pause)
      (if (and (entlast) (= (cdr (assoc 0 (entget (entlast)))) "VIEWPORT"))
        (progn
          (setvar "CMDECHO" 0)
          (vl-cmdf "_.CHPROP" (entlast) "" "_LA" vpLayer "")
        )
      )
      (pk:end)
    )
  )
  (princ)
)

;; VZ - Dat ti le khung Viewport va tao/dat DimStyle tuong ung (D<scale> hoac DM<scale>)
(defun c:vz ( / zxp isM stName scVal decVal )
  (pk:begin "VZ" '("CMDECHO" "DIMSCALE" "DIMTXSTY") nil nil)
  (setvar "CMDECHO" 0)
  (initget 6)
  (setq zxp (getreal "\nNh\U+1EADp t\U+1EC9 l\U+1EC7 cho khung Viewport 1:<gia tri>: "))
  (if (and zxp (> zxp 0.0))
    (progn
      (setq isM (= (getvar "INSUNITS") 6))
      (if (= (getvar "TILEMODE") 0)
        (if isM
          (vl-cmdf "_.ZOOM" (strcat (rtos (/ 1000.0 zxp) 2 6) "xp"))
          (vl-cmdf "_.ZOOM" (strcat "1/" (rtos zxp 2 4) "xp"))
        )
      )
      (if isM
        (setq stName (strcat "DM" (rtos zxp 2 0))
              scVal  (/ (float zxp) 1000.0)
              decVal 2)
        (setq stName (strcat "D" (rtos zxp 2 0))
              scVal  (float zxp)
              decVal 0)
      )
      (if (tblsearch "DIMSTYLE" stName)
        (vl-cmdf "_.-DIMSTYLE" "_R" stName)
        (progn
          (pk:ensure-dimstyle stName scVal 2.5 decVal)
          (vl-cmdf "_.-DIMSTYLE" "_R" stName)
        )
      )
      (pk:keep-var "DIMSCALE")
      (pk:keep-var "DIMTXSTY")
      (setq SCALE (getvar "DIMSCALE"))
    )
  )
  (pk:end)
  (princ)
)

;; VZZ - Dat ti le Viewport dang N/M
(defun c:vzz ( / zxp )
  (pk:begin "VZZ" '("CMDECHO") nil nil)
  (setq zxp (getstring "\nNh\U+1EADp t\U+1EC9 l\U+1EC7 cho khung Viewport d\U+1EA1ng N/M: "))
  (if (and zxp (/= zxp ""))
    (vl-cmdf "_.ZOOM" (strcat zxp "xp"))
  )
  (pk:end)
  (princ)
)

;; ----------------------------------------------------------------------------------------------------------------------
;; VA/VS/VB/VC: nguoi dung QUET CHON (cua so, cat chon, chon tung khung) bang ssget roi moi chay MVIEW.
;; (Ban truoc dung vong lap `command pause` nen moi lan chi chon duoc 1 khung, khong quet chon duoc.)
;; ----------------------------------------------------------------------------------------------------------------------
(defun PK005:in-layout ( / )
  (cond
    ((= (getvar "TILEMODE") 1) (princ "\n[PKTTC] Hay chuyen sang tab Layout de chon khung nhin Viewport.") nil)
    (T (if (> (getvar "CVPORT") 1) (vl-cmdf "_.PSPACE")) T)
  )
)

(defun PK005:mview-sel ( opt1 opt2 / ss )
  (if (PK005:in-layout)
    (progn
      (princ "\nChon cac khung nhin Viewport (quet chon duoc): ")
      (if (setq ss (ssget '((0 . "VIEWPORT"))))
        (if opt2
          (vl-cmdf "_.MVIEW" opt1 opt2 ss "")
          (vl-cmdf "_.MVIEW" opt1 ss "")
        )
        (princ "\n[PKTTC] Khong chon duoc Viewport nao.")
      )
    )
  )
  (princ)
)

;; VA - Khoa khung nhin Viewport
(defun C:VA () (PK005:mview-sel "_L" "_ON"))

;; VS - Mo khoa khung nhin Viewport
(defun C:VS () (PK005:mview-sel "_L" "_OFF"))

;; VD - Cat Clip khung nhin Viewport (chay thang VPCLIP: chon khung, chon da giac/doi tuong nhu goc)
(defun C:VD () (if (PK005:in-layout) (vl-cmdf "_.VPCLIP")) (princ))

;; VF - Chuyen doi tuong kin thanh khung nhin Viewport tren GN-VPORT-NP
(defun C:VF ( / e )
  (if (PK005:in-layout)
    (progn
      (pk:begin "VF" '("CLAYER") T nil)
      (setq e (entsel "\nChon doi tuong kin (Polyline, Circle...) de tao khung nhin Viewport: "))
      (if e
        (progn
          (setvar "CLAYER" (pk:layer-for "VPORT"))
          (vl-cmdf "_.MVIEW" "_O" (car e))
        )
      )
      (pk:end)
    )
  )
  (princ)
)

;; VC - Tat hien thi khung nhin VIEWPORT (quet chon duoc)
(defun C:VC () (PK005:mview-sel "_OFF" nil))

;; VB - Bat hien thi khung nhin VIEWPORT (quet chon duoc)
(defun C:VB () (PK005:mview-sel "_ON" nil))
(princ)
