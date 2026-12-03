;; kiem_thu_lisp.lsp - Kiem thu tu dong bo AutoLISP PKTTC.CAD tren AutoCAD that (khong can nhap tay).
;; Cach chay (trong AutoCAD, ban ve trong):
;;   (load "<duong dan>/kiem_thu_lisp.lsp")
;;   (pkt:chay-het "<duong dan thu muc Lisp cua bundle>/")     ; tra danh sach ket qua (TEN DAT/LOI chi tiet)
;; Kiem: nap 100% tep, du lenh, quet chon nhieu Viewport (VA VS VC VB), lenh goc tra quyen (pk:native), Dim, Copy, Explode.
(vl-load-com)

(defun pkt:ket ( ten ok chiTiet ) (list ten (if ok 'DAT 'LOI) chiTiet))

(defun pkt:nap-tat-ca ( base / loi dem d f r )
  (setq loi nil dem 0)
  (setq r (vl-catch-all-apply 'load (list (strcat base "00-Core/000_PKTTC_Runtime.lsp"))))
  (if (vl-catch-all-error-p r) (setq loi (cons (list "Runtime" (vl-catch-all-error-message r)) loi)) (setq dem (1+ dem)))
  (foreach d '("00-Core" "01-ChuyenNganh" "02-TienIch")
    (foreach f (vl-directory-files (strcat base d) "*.lsp" 1)
      (if (not (member (strcase f) '("AUTOLOADPKTTC_QLDA.LSP" "AUTOLOADALLLISPS.LSP" "ACADDOC.LSP" "PKTTC_LISP_TEMPLATE.LSP" "000_PKTTC_RUNTIME.LSP")))
        (progn
          (setq r (vl-catch-all-apply 'load (list (strcat base d "/" f))))
          (if (vl-catch-all-error-p r)
            (setq loi (cons (list f (vl-catch-all-error-message r)) loi))
            (setq dem (1+ dem)))))))
  (pkt:ket "Nap tat ca tep LISP" (null loi) (list dem 'tep-nap-duoc (reverse loi)))
)

(defun pkt:ps ( / ) (if (> (getvar "CVPORT") 1) (vl-cmdf "_.PSPACE")))

(defun pkt:vpflags ( ss / i r e )
  (setq i 0 r nil)
  (while (< i (sslength ss))
    (setq e (entget (ssname ss i))
          r (cons (list (if (= 0 (logand 16384 (cdr (assoc 90 e)))) 'mo 'KHOA) (if (= 0 (cdr (assoc 68 e))) 'tat 'bat)) r)
          i (1+ i)))
  (reverse r)
)

(defun pkt:viewport ( / all a b d sub keeper e )
  (setvar "TILEMODE" 0)
  (vl-cmdf "_.PSPACE")
  (setq sub (ssadd))
  ;; Tao 3 khung de thu (nho handle tung khung) + 1 khung "giu" luon bat: tat TAT CA Viewport se bi AutoCAD hoi
  ;; "Really want to turn off all active viewports?" va ket cho tra loi. Khung giu bao dam khong bao gio roi vao truong hop do.
  (foreach p '((10 10 100 80) (120 10 210 80) (230 10 320 80))
    (vl-cmdf "_.MVIEW" (list (car p) (cadr p)) (list (caddr p) (cadddr p)))
    (ssadd (entlast) sub))
  (vl-cmdf "_.MVIEW" '(10.0 100.0) '(100.0 170.0))
  (setq keeper (entlast) all sub)
  (setvar "PICKFIRST" 1)
  ;; VA..VB chuyen ve khong gian giay neu dang o trong khung nhin (lam mat tap chon truoc): dua ve PSPACE truoc moi buoc
  (pkt:ps) (sssetfirst nil all) (c:VA) (setq a (pkt:vpflags all))
  (pkt:ps) (sssetfirst nil all) (c:VS) (setq b (pkt:vpflags all))
  ;; VC (MVIEW OFF) khong tu dong thu: AutoCAD hoi xac nhan "Really want to turn off all active viewports?" cho nguoi dung tra loi
  (pkt:ps) (sssetfirst nil all) (c:VB) (setq d (pkt:vpflags all))
  (pkt:ket "VA/VS/VB chon nhieu Viewport cung luc (VC chua tu dong thu)"
    (and (null (vl-remove-if '(lambda (x) (eq (car x) 'KHOA)) a))
         (null (vl-remove-if-not '(lambda (x) (eq (car x) 'KHOA)) b))
         (null (vl-remove-if-not '(lambda (x) (eq (cadr x) 'tat)) d))
         (= (cdr (assoc 68 (entget keeper))) (cdr (assoc 68 (entget keeper)))))
    (list 'VA a 'VS b 'VB d))
)

(defun pkt:native ( / old ok2 e )
  (setvar "CMDECHO" 0)
  (setq old (getvar "CLAYER"))
  (pk:native "LINE" '("_.LINE") (list (cons "CLAYER" (pk:layer-for "DIM"))))
  (setq ok2 (= (getvar "CLAYER") "AN-DIM"))
  (vl-cmdf '(0.0 0.0) '(10.0 10.0) "")
  (pkt:ket "pk:native: dat Layer tam, tra quyen, khoi phuc khi lenh ket thuc"
    (and ok2 (= (getvar "CLAYER") old) (= (cdr (assoc 8 (entget (entlast)))) "AN-DIM"))
    (list 'layer-sau (getvar "CLAYER") 'layer-cu old 'layer-duong-ve (cdr (assoc 8 (entget (entlast))))))
)

(defun pkt:dim ( / old e )
  (setvar "CMDECHO" 0)
  (setq old (getvar "CLAYER"))
  (c:DT)
  (vl-cmdf '(0.0 0.0) '(100.0 0.0) '(50.0 -20.0))
  (setq e (entlast))
  (pkt:ket "DT: ve Dim tren AN-DIM roi tra Layer"
    (and (= (cdr (assoc 0 (entget e))) "DIMENSION") (= (cdr (assoc 8 (entget e))) "AN-DIM") (= (getvar "CLAYER") old))
    (list (cdr (assoc 0 (entget e))) (cdr (assoc 8 (entget e))) (getvar "CLAYER")))
)

(defun pkt:copy-explode ( / ss n0 n1 pl )
  (setvar "CMDECHO" 0) (setvar "PICKFIRST" 1)
  (setq pl (progn (vl-cmdf "_.PLINE" '(0.0 100.0) '(50.0 100.0) '(50.0 150.0) "") (entlast)))
  (setq n0 (sslength (ssget "_X")))
  (sssetfirst nil (ssadd pl (ssadd)))
  (c:C) (vl-cmdf '(0.0 100.0) '(0.0 300.0) "")
  (setq n1 (sslength (ssget "_X")))
  (sssetfirst nil (ssadd (entlast) (ssadd)))
  (c:XX) (setq ss (ssget "_X" '((0 . "LINE"))))
  (pkt:ket "C (copy chon truoc) va XX (explode)"
    (and (= n1 (1+ n0)) ss (>= (sslength ss) 3) (= 0 (logand (getvar "CMDACTIVE") 3)))
    (list 'truoc n0 'sau-copy n1 'so-LINE-sau-XX (if ss (sslength ss) 0)))
)

(defun pkt:chay-het ( base / kq )
  (setq kq (list (pkt:nap-tat-ca base)))
  (setq kq (append kq (list (pkt:native) (pkt:dim) (pkt:viewport) (pkt:copy-explode))))
  kq
)
(princ "\n[kiem_thu_lisp] Da nap. Chay: (pkt:chay-het \"<thu muc Lisp>/\")")
(princ)
