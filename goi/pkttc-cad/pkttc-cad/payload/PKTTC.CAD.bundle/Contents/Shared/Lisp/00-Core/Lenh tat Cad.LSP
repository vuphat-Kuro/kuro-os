(vl-load-com)
;; ======================================================================================================================
;; Lenh tat Cad.LSP - Da chuan hoa theo 000_PKTTC_Runtime.lsp & PT-CAD STANDARD (2026-12-01)
;; ======================================================================================================================

(defun PKLT:run ( cmdName cmdList layerKind / )
  ;; Chay thang lenh goc (chon cua so, tuy chon... nhu ban dau). Co layerKind: doi Layer chuan trong luc chay lenh, tu khoi phuc sau do
  (if layerKind
    (pk:native (vl-string-left-trim "_.-" (car cmdList)) cmdList (list (cons "CLAYER" (pk:layer-for layerKind))))
    (progn (apply 'vl-cmdf cmdList) (princ))
  )
)

(defun C:CC  () (PKLT:run "CC"  '("_.CIRCLE") nil))
(defun C:FF  () (PKLT:run "FF"  '("_.DIST") nil))
(defun C:X   () (PKLT:run "X"   '("_.EXTEND") nil))
(defun C:A   () (PKLT:run "A"   '("_.FILLET") nil))
(defun C:F   () (PKLT:run "F"   '("_.LINE") nil))
(defun C:FE  () (PKLT:run "FE"  '("_.MATCHPROP") nil))
(defun C:QQ  () (PKLT:run "QQ"  '("_.OFFSET") nil))
(defun C:FR  () (PKLT:run "FR"  '("_.PLINE") nil))
(defun C:RT  () (PKLT:run "RT"  '("_.MTEXT") "TEXT"))
(defun C:QD  () (PKLT:run "QD"  '("_.QDIM") "DIM"))
(defun C:t4  () (vl-cmdf "_.QUICKPROPERTIES") (princ))
(defun C:T   () (PKLT:run "T"   '("_.TEXT") "TEXT"))
(defun c:Q   () (vl-cmdf "_.U") (princ))
(defun c:WW  () (if c:breakline (c:breakline) (vl-cmdf "_.BREAKLINE")) (princ))
(defun c:GG  () (if c:vpscale   (c:vpscale)   (vl-cmdf "_.VPSCALE"))   (princ))
(defun c:DY  () (PKLT:run "DY"  '("_.LENGTHEN" "_DY") nil))
(defun c:DCS () (PKLT:run "DCS" '("_DIMCONTINUE" "_S") "DIM"))
(defun c:XZ  () (PKLT:run "XZ"  '("_.XLINE") nil))
(defun c:ZX  () (PKLT:run "ZX"  '("_.XLINE" "_H") nil))
(defun c:ZXX () (PKLT:run "ZXX" '("_.XLINE" "_V") nil))
(defun C:3fr () (PKLT:run "3fr" '("_.3DPOLY") nil))
(defun C:ccs () (PKLT:run "ccs" '("_.UCS") nil))

;; --- Copy / Move / Rotate / Stretch / Scale / Mirror / DrawOrder voi Space ---
(defun PKLT:edit-prev ( cmdName acadCmd optArgs / ss )
  ;; Chon truoc bang ssget (quet chon duoc) roi giao lenh goc cho nguoi dung de chon diem; Enter/Space goi lai tap chon truoc (P)
  (setq ss (cond ((ssget)) ((ssget "_P"))))
  (if ss
    (apply 'vl-cmdf (append (list acadCmd ss "") optArgs))
    (princ (strcat "\n[PKTTC] Khong co tap doi tuong nao cho lenh " cmdName "."))
  )
  (princ)
)

(defun C:C   () (PKLT:edit-prev "C"   "_.COPY"      '("_M")))
(defun C:R   () (PKLT:edit-prev "R"   "_.MOVE"      nil))
(defun C:RO  () (PKLT:edit-prev "RO"  "_.ROTATE"    nil))
(defun C:S   () (PKLT:edit-prev "S"   "_.STRETCH"   nil))
(defun C:SC  () (PKLT:edit-prev "SC"  "_.SCALE"     nil))
(defun C:RF  () (PKLT:edit-prev "RF"  "_.MIRROR"    nil))
(defun C:DRO () (PKLT:edit-prev "DRO" "_.DRAWORDER" nil))

;; --- Scale Reference (co kiem tra nil) ---
(defun C:SCR ( / SS pt1 pt2 )
  (pk:begin "SCR" '("OSMODE") T nil)
  (setq SS (ssget))
  (if SS (setq pt1 (getpoint "\nCh\U+1ECDn \U+0111i\U+1EC3m g\U+1ED1c: ")))
  (if pt1 (setq pt2 (getpoint pt1 "\nCh\U+1ECDn \U+0111i\U+1EC3m \U+0111\U+1ECBnh gi\U+00E1 tr\U+1ECB Scale: ")))
  (if (and SS pt1 pt2)
    (vl-cmdf "_.SCALE" SS "" "_non" pt1 "_R" "_non" pt1 "_non" pt2 pause)
  )
  (pk:end)
  (princ)
)

(defun C:S1 ( / ss )
  (or
    (and (setq ss (ssget "_P")) (not (equal '(nil nil) (sssetfirst nil ss))))
    (prompt "\n** Kh\U+00F4ng c\U+00F3 \U+0111\U+1ED1i t\U+01B0\U+1EE3ng n\U+00E0o \U+0111\U+01B0\U+1EE3c ch\U+1ECDn **")
  )
  (princ)
)

;; --- EXPLODE nhieu doi tuong ---
(defun c:XX ( / ss )
  ;; Chon truoc bang ssget (quet chon duoc) roi EXPLODE ca tap voi QAFLAGS = 1 (thieu QAFLAGS thi EXPLODE chi nhan tung doi tuong).
  ;; QAFLAGS nam trong khung pk:begin/pk:end nen Esc hay U deu tra ve gia tri cu.
  (pk:begin "XX" '("QAFLAGS") T nil)
  (if (setq ss (ssget))
    (progn (setvar "QAFLAGS" 1) (vl-cmdf "_.EXPLODE" ss ""))
  )
  (pk:end)
  (princ)
)

(defun c:PUA ( / )
  (pk:begin "PUA" '("CMDECHO") T nil)
  (setvar "CMDECHO" 0)
  (repeat 3 (vl-cmdf "_.-PURGE" "_A" "*" "_N"))
  (prompt "\n[PKTTC] All clear (Purged all unused objects)!")
  (pk:end)
  (princ)
)

;; --- Bat/Tat QPMODE ---
(defun c:QR ( / )
  (if (= (getvar "QPMODE") 0)
    (setvar "QPMODE" 1)
    (setvar "QPMODE" 0)
  )
  (princ)
)
(princ)
