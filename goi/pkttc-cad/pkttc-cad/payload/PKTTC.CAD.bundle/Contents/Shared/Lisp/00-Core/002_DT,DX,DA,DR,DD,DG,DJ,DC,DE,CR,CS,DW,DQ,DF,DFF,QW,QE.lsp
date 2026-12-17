(vl-load-com)
;; ======================================================================================================================
;; 002_DT,DX,DA,DR,DD,DG,DJ,DC,DE,CR,CS,DW,DQ,DF,DFF,QW,QE.lsp
;; Da chuan hoa theo 000_PKTTC_Runtime.lsp & PT-CAD STANDARD (2026-12-01)
;; ======================================================================================================================

(defun PK002:run-dim ( cmdName cmdList layerKind / )
  ;; Dat Layer chuan roi chay thang lenh Dim goc (chon diem, doi tuong, tuy chon nhu ban dau); Layer cu tu khoi phuc khi lenh ket thuc
  (pk:native (vl-string-left-trim "_.-" (car cmdList)) cmdList (list (cons "CLAYER" (pk:layer-for layerKind))))
)

;; --- Nhom lenh ve Dimension (AN-DIM) & Tam duong tron (GN-AXIS-CL) ---
(defun C:DT () (PK002:run-dim "DT" '("_dimlinear") "DIM"))
(defun C:DX () (PK002:run-dim "DX" '("_dimaligned") "DIM"))
(defun C:DA () (PK002:run-dim "DA" '("_dimarc") "DIM"))
(defun C:DR () (PK002:run-dim "DR" '("_dimradius") "DIM"))
(defun C:DD () (PK002:run-dim "DD" '("_dimdiameter") "DIM"))
(defun C:DG () (PK002:run-dim "DG" '("_dimangular") "DIM"))
(defun C:DJ () (PK002:run-dim "DJ" '("_dimjogged") "DIM"))
(defun C:DC () (PK002:run-dim "DC" '("_dimcontinue") "DIM"))
(defun C:DE () (PK002:run-dim "DE" '("_dimedit" "_Oblique") "DIM"))
(defun C:CR () (vl-cmdf "_dimcen") (princ)) ; chi dat bien DIMCEN, khong ve doi tuong nen khong doi Layer
(defun C:CS () (PK002:run-dim "CS" '("_dimcenter") "AXIS"))

;; ======================================================================================================================
;; DW - Cat chan duong kich thuoc | DQ - Giong cac duong kich thuoc bang nhau
;; ======================================================================================================================
(defun Lay_Hinh_Chieu ( Dc1 P1 P2 / Dc2 )
  (setq Dc2 (polar Dc1 (+ (/ pi 2.0) (angle P1 P2)) 100.0))
  (inters P1 P2 Dc1 Dc2 nil)
)

(defun PK002:align-dims ( mode / Taphop Pt1 Sophantu Sodem Lis1 Old13 Old14 Old10 Pt10 Pt13 Pt14 St Ang Pt2 Hc Hc1 Hc2 )
  (pk:begin (if (= mode "CUT") "DW" "DQ") '("CMDECHO" "OSMODE") T nil)
  (setvar "CMDECHO" 0)
  (setq Taphop (ssget '((0 . "DIMENSION"))))
  (if Taphop
    (setq Pt1
      (getpoint
        (if (= mode "CUT")
          "\nCh\U+1ECDn \U+0111i\U+1EC3m ch\U+00E2n \U+0111\U+01B0\U+1EDDng k\U+00EDch th\U+01B0\U+1EDBc m\U+1EDBi: "
          "\nCh\U+1ECDn \U+0111i\U+1EC3m gi\U+00F3ng \U+0111\U+01B0\U+1EDDng k\U+00EDch th\U+01B0\U+1EDBc m\U+1EDBi: "
        )
      )
    )
  )
  (if (and Taphop Pt1)
    (progn
      (setq Sophantu (sslength Taphop)
            Sodem 0)
      (while (< Sodem Sophantu)
        (setq Lis1 (entget (ssname Taphop Sodem))
              Pt10 (cdr (assoc 10 Lis1))
              Pt13 (cdr (assoc 13 Lis1))
              Pt14 (cdr (assoc 14 Lis1))
              St   (cdr (assoc 70 Lis1))
              Pt2  nil
        )
        (cond
          ((or (= 32 St) (= 0 St) (= 160 St))
            (setq Ang (cdr (assoc 50 Lis1))
                  Pt2 (polar Pt1 Ang 500.0))
          )
          ((or (= 33 St) (= 1 St) (= 161 St))
            (if (not (equal Pt13 Pt14 1e-9))
              (setq Pt2 (polar Pt1 (angle Pt13 Pt14) 500.0))
            )
          )
        )
        (if Pt2
          (if (= mode "CUT")
            (progn
              (setq Old13 (assoc 13 Lis1)
                    Old14 (assoc 14 Lis1)
                    Hc1   (cons 13 (Lay_Hinh_Chieu Pt13 Pt1 Pt2))
                    Hc2   (cons 14 (Lay_Hinh_Chieu Pt14 Pt1 Pt2))
                    Lis1  (subst Hc1 Old13 Lis1)
                    Lis1  (subst Hc2 Old14 Lis1)
              )
              (entmod Lis1)
            )
            (progn
              (setq Old10 (assoc 10 Lis1)
                    Hc    (cons 10 (Lay_Hinh_Chieu Pt10 Pt1 Pt2))
                    Lis1  (subst Hc Old10 Lis1)
              )
              (entmod Lis1)
            )
          )
        )
        (setq Sodem (1+ Sodem))
      )
    )
  )
  (pk:end)
  (princ)
)

(defun C:DW () (PK002:align-dims "CUT"))
(defun C:DQ () (PK002:align-dims "LINE"))

;; ======================================================================================================================
;; DF - Tao hoac dat DimStyle chuan PT-CAD (ho tro D<scale>, DM<scale> neu INSUNITS=6, hoac DA3-<scale>)
;; ======================================================================================================================
(defun c:DF ( / a isM stName scVal decVal )
  (pk:begin "DF" '("CMDECHO" "DIMSCALE" "DIMTXSTY") nil nil)
  (setvar "CMDECHO" 0)
  (initget 6)
  (setq a (getreal "\nNh\U+1EADp t\U+1EC9 l\U+1EC7 Dimension (vd 50 cho D50/DM50, ho\U+1EB7c A3 dung lenh DA3): "))
  (if (and a (> a 0.0))
    (progn
      (setq isM (= (getvar "INSUNITS") 6))
      (if isM
        (setq stName (strcat "DM" (rtos a 2 0))
              scVal  (/ (float a) 1000.0)
              decVal 2)
        (setq stName (strcat "D" (rtos a 2 0))
              scVal  (float a)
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
      (princ (strcat "\n[PT-CAD] Da kich hoat DimStyle: " stName " (DIMSCALE=" (rtos (getvar "DIMSCALE") 2 3) ")."))
    )
  )
  (pk:end)
  (princ)
)

;; ======================================================================================================================
;; DFF - Dat DimStyle theo ty le Viewport dang hien hanh (chong crash Model/Console)
;; ======================================================================================================================
(defun c:DFF ( / doc vp ent cvscale a isM stName scVal decVal )
  (pk:begin "DFF" '("CMDECHO" "DIMSCALE" "DIMTXSTY") nil nil)
  (setvar "CMDECHO" 0)
  (if (and (= (getvar "TILEMODE") 0) (> (getvar "CVPORT") 1) (setq doc (pk:get-actdoc)))
    (progn
      (setq vp (vl-catch-all-apply 'vla-get-ActivePViewport (list doc)))
      (if (and vp (not (vl-catch-all-error-p vp)))
        (progn
          (setq cvscale (vla-get-CustomScale vp))
          (if (and cvscale (> cvscale 0.0))
            (progn
              (setq isM (and (= (getvar "INSUNITS") 6) (> cvscale 0.09)))
              (if isM
                (setq a      (/ 1000.0 cvscale)
                      stName (strcat "DM" (rtos a 2 0))
                      scVal  (/ 1.0 cvscale)
                      decVal 2)
                (setq a      (/ 1.0 cvscale)
                      stName (strcat "D" (rtos a 2 0))
                      scVal  a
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
              (princ (strcat "\n[PT-CAD] DimStyle theo Viewport: " stName))
            )
          )
        )
        (princ "\n[PKTTC] Khong doc duoc Viewport hien hanh.")
      )
    )
    (princ "\n[PKTTC] Hay kich hoat ben trong 1 Viewport tren Layout (MSPACE) truoc khi go DFF.")
  )
  (pk:end)
  (princ)
)

;; ======================================================================================================================
;; QW - Tao nhanh Leader khong chua Mtext (Layer AN-DIM)
;; ======================================================================================================================
(defun c:QW ( / p1 p2 )
  (pk:begin "QW" '("CLAYER" "CMDECHO" "OSMODE") T nil)
  (setvar "CMDECHO" 0)
  (setvar "CLAYER" (pk:layer-for "DIM"))
  (setq p1 (getpoint "\nCh\U+1ECDn \U+0111i\U+1EC3m \U+0111\U+1EA7u c\U+1EE7a Leader: "))
  (if p1 (setq p2 (getpoint p1 "\nCh\U+1ECDn \U+0111i\U+1EC3m cu\U+1ED1i c\U+1EE7a Leader: ")))
  (if (and p1 p2)
    (progn
      (setvar "OSMODE" 0)
      (vl-cmdf "_.LEADER" "_non" p1 "_non" p2 "" "" "_N")
    )
  )
  (pk:end)
  (princ)
)

;; ======================================================================================================================
;; QE - Tao nhanh Leader co chua Mtext (Layer AN-DIM, thay sendkeys bang pk:sendkeys)
;; ======================================================================================================================
(defun c:QE ( / p1 p2 esel nd )
  (pk:begin "QE" '("CLAYER" "CMDECHO" "OSMODE") T nil)
  (setvar "CMDECHO" 0)
  (setvar "CLAYER" (pk:layer-for "DIM"))
  (setq p1 (getpoint "\nCh\U+1ECDn \U+0111i\U+1EC3m \U+0111\U+1EA7u c\U+1EE7a Leader: "))
  (if p1 (setq p2 (getpoint p1 "\nCh\U+1ECDn \U+0111i\U+1EC3m cu\U+1ED1i c\U+1EE7a Leader: ")))
  (if (and p1 p2)
    (progn
      (pk:sendkeys "^+")
      (pk:sendkeys "^+{F1}")
      (setq esel (entsel "\nCh\U+1ECDn TEXT/MTEXT l\U+1EA5y n\U+1ED9i dung (ho\U+1EB7c Enter \U+0111\U+1EC3 nh\U+1EADp): "))
      (if esel
        (setq nd (cdr (assoc 1 (entget (car esel)))))
        (setq nd (getstring T "\nNh\U+1EADp n\U+1ED9i dung ghi ch\U+00FA: "))
      )
      (if (and nd (/= nd ""))
        (progn
          (setvar "OSMODE" 0)
          (vl-cmdf "_.LEADER" "_non" p1 "_non" p2 "" "" "_Mtext" nd "")
        )
      )
    )
  )
  (pk:end)
  (princ)
)
(princ)
