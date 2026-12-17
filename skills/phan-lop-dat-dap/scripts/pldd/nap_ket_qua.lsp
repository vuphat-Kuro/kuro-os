;; Nap ket qua phan lop dat dap (GD2-16, DH-80) vao ban ve dang mo.
;; Xoa doi tuong cu tren cac layer RD-FILL-* roi ve lai tu tep du lieu (chay lai khong bi chong doi).
;; Dong du lieu (ASCII, ngan cach |):
;;   L|ten layer|mau ACI|net (1/100 mm)|in (1/0)
;;   P|layer|kin (1/0)|x,y;x,y;...
;;   T|layer|cao chu|x,y|noi dung
(defun pl:tach (s d / p r)
  (while (setq p (vl-string-search d s))
    (setq r (cons (substr s 1 p) r)
          s (substr s (+ p 1 (strlen d)))))
  (reverse (cons s r)))

(defun pl:diem (s / xy)
  (setq xy (pl:tach s ","))
  (list (atof (car xy)) (atof (cadr xy))))

(defun pl:nap (tep / f dong a ss i n pts)
  (vl-load-com)
  ;; bản vẽ có thể mở ở tab Layout: luôn vẽ vào không gian Model
  (setvar "TILEMODE" 1)
  (setvar "CTAB" "Model")
  (if (setq ss (ssget "_X" '((8 . "RD-FILL-*"))))
    (progn (setq i 0)
           (repeat (sslength ss) (entdel (ssname ss i)) (setq i (1+ i)))))
  ;; chữ kết quả dùng TextStyle Arial (TrueType, Unicode) theo chuẩn PT-CAD, không dùng SHX; chưa có thì tạo
  (if (not (tblsearch "STYLE" "Arial"))
    (entmake (list '(0 . "STYLE") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbTextStyleTableRecord")
                   '(2 . "Arial") '(70 . 0) '(40 . 0.0) '(41 . 1.0) '(50 . 0.0) '(71 . 0) '(42 . 2.5) '(3 . "arial.ttf") '(4 . ""))))
  (setq f (open tep "r") n 0)
  (while (setq dong (read-line f))
    (setq a (pl:tach dong "|"))
    (cond
      ((= (car a) "L")
       (if (not (tblsearch "LAYER" (nth 1 a)))
         (entmake (list '(0 . "LAYER") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbLayerTableRecord")
                        (cons 2 (nth 1 a)) '(70 . 0) (cons 62 (atoi (nth 2 a))) '(6 . "Continuous")
                        (cons 370 (atoi (nth 3 a))) (cons 290 (atoi (nth 4 a)))))))
      ((= (car a) "P")
       (setq pts (mapcar 'pl:diem (pl:tach (nth 3 a) ";")))
       (if (entmake (append (list '(0 . "LWPOLYLINE") '(100 . "AcDbEntity") (cons 8 (nth 1 a))
                                  '(100 . "AcDbPolyline") (cons 90 (length pts)) (cons 70 (atoi (nth 2 a))))
                            (mapcar '(lambda (p) (cons 10 p)) pts)))
         (setq n (1+ n))))
      ((= (car a) "T")
       (if (entmake (list '(0 . "TEXT") (cons 8 (nth 1 a)) (cons 7 "Arial") (cons 10 (append (pl:diem (nth 3 a)) '(0.0)))
                          (cons 40 (atof (nth 2 a))) (cons 1 (nth 4 a))))
         (setq n (1+ n))))))
  (close f)
  (princ (strcat "\nPLDD_NAP: " (itoa n) " doi tuong"))
  (princ))
