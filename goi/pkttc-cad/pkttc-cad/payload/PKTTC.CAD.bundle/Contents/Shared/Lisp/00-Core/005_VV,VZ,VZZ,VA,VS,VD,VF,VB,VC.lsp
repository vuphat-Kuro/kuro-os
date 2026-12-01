(vl-load-com)
;; ======================================================================================================================
;; 005_VV,VZ,VZZ,VA,VS,VD,VF,VB,VC.lsp - Cac lenh hieu chinh VIEWPORT theo PT-CAD (GN-VPORT-NP)
;; Da chuan hoa theo 000_PKTTC_Runtime.lsp & PT-CAD STANDARD (2026-12-01)
;; ======================================================================================================================

;; VV - Tao khung Viewport tren Layer chuan GN-VPORT-NP (No-Plot)
(defun C:VV ( / vpLayer )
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

;; VA - Khoa khung nhin Viewport
(defun C:VA () (pk:begin "VA" '() nil nil) (command "_.MVIEW" "_L" "_ON") (while (> (logand (getvar "CMDACTIVE") 3) 0) (command pause)) (pk:end) (princ))

;; VS - Mo khoa khung nhin Viewport
(defun C:VS () (pk:begin "VS" '() nil nil) (command "_.MVIEW" "_L" "_OFF") (while (> (logand (getvar "CMDACTIVE") 3) 0) (command pause)) (pk:end) (princ))

;; VD - Cat Clip khung nhin Viewport (giu tren GN-VPORT-NP)
(defun C:VD () (pk:begin "VD" '("CLAYER") T nil) (setvar "CLAYER" (pk:layer-for "VPORT")) (command "_.VPCLIP") (while (> (logand (getvar "CMDACTIVE") 3) 0) (command pause)) (pk:end) (princ))

;; VF - Chuyen doi tuong kin thanh khung nhin Viewport tren GN-VPORT-NP
(defun C:VF () (pk:begin "VF" '("CLAYER") T nil) (setvar "CLAYER" (pk:layer-for "VPORT")) (command "_.MVIEW" "_Object") (while (> (logand (getvar "CMDACTIVE") 3) 0) (command pause)) (pk:end) (princ))

;; VC - Tat hien thi khung nhin VIEWPORT
(defun C:VC () (pk:begin "VC" '() nil nil) (command "_.MVIEW" "_OFF") (while (> (logand (getvar "CMDACTIVE") 3) 0) (command pause)) (pk:end) (princ))

;; VB - Bat hien thi khung nhin VIEWPORT
(defun C:VB () (pk:begin "VB" '() nil nil) (command "_.MVIEW" "_ON") (while (> (logand (getvar "CMDACTIVE") 3) 0) (command pause)) (pk:end) (princ))
(princ)
