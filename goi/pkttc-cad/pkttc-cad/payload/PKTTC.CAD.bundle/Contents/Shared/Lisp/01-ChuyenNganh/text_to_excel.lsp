;;; ============================================================
;;; TEXT_TO_EXCEL.LSP (v6 - Da bo sung pk:begin/pk:end, bo (exit), cuc bo hoa bien)
;;; Lenh: TEXTOEXCEL
;;; ============================================================

(defun c:TEXTOEXCEL ( / ss i ent entdata txtval pt txtlist sorted-list final-list
                        xl-app xl-wb xl-ws is-protected test-result test-result2 test-rng write-mode rng
                        last-row start-row row-tol all-y prev-y row-idx ri ci
                        row-items rec r-acad c-acad tval xl-row xl-col
                        count-written num-rows item cy err-count write-ok col-name addr ok )
  (vl-load-com)
  (pk:begin "TEXTOEXCEL" '() nil nil)
  (princ "\n=== TEXT TO EXCEL v6 ===")
  (setq ok T)

  (setq xl-app (vl-catch-all-apply 'vlax-get-object '("Excel.Application")))
  (if (or (null xl-app) (vl-catch-all-error-p xl-app))
    (progn (princ "\n[PKTTC] Khong tim thay Excel dang mo!") (setq ok nil))
  )

  (if ok
    (progn
      (setq xl-wb (vl-catch-all-apply 'vlax-get-property (list xl-app "ActiveWorkbook")))
      (if (or (null xl-wb) (vl-catch-all-error-p xl-wb))
        (progn (princ "\n[PKTTC] Khong co Workbook dang mo trong Excel!") (setq ok nil))
      )
    )
  )

  (if ok
    (progn
      (vl-catch-all-apply
        '(lambda ()
          (vlax-put-property xl-app "Interactive" :vlax-true)
          (vlax-put-property xl-app "DisplayAlerts" :vlax-false)
        )
        nil
      )
      (setq xl-ws (vl-catch-all-apply 'vlax-get-property (list xl-wb "ActiveSheet")))
      (if (or (null xl-ws) (vl-catch-all-error-p xl-ws))
        (progn (princ "\n[PKTTC] Khong co Sheet!") (setq ok nil))
      )
    )
  )

  (if ok
    (progn
      (princ (strcat "\n  Workbook: " (vlax-get-property xl-wb "Name")))
      (princ (strcat "\n  Sheet   : " (vlax-get-property xl-ws "Name")))
      (setq is-protected (vl-catch-all-apply 'vlax-get-property (list xl-ws "ProtectContents")))
      (if (and (not (vl-catch-all-error-p is-protected)) (eq is-protected :vlax-true))
        (progn
          (princ "\n[PKTTC] CANH BAO: Sheet dang bi PROTECTED! Hay Unprotect Sheet truoc.")
          (setq ok nil)
        )
      )
    )
  )

  (if ok
    (progn
      (setq test-result
        (vl-catch-all-apply
          '(lambda ()
            (setq test-rng (vlax-get-property xl-ws "Range" "A1"))
            (vlax-put-property test-rng "Value2" "TEST_OK")
          )
          nil
        )
      )
      (if (vl-catch-all-error-p test-result)
        (progn
          (setq test-result2
            (vl-catch-all-apply
              '(lambda ()
                (setq test-rng (vlax-get-property xl-ws "Range" "A1"))
                (vlax-put-property test-rng "FormulaLocal" "TEST_OK")
              )
              nil
            )
          )
          (if (vl-catch-all-error-p test-result2)
            (progn (princ "\n[PKTTC] Khong the ghi vao Excel.") (setq ok nil))
            (setq write-mode 2)
          )
        )
        (progn
          (setq write-mode 1)
          (vl-catch-all-apply '(lambda () (vlax-put-property (vlax-get-property xl-ws "Range" "A1") "Value2" "")) nil)
        )
      )
    )
  )

  (if ok
    (progn
      (princ "\nChon cac TEXT can xuat sang Excel...")
      (setq ss (ssget '((0 . "TEXT,MTEXT"))))
      (if (null ss)
        (progn (princ "\n[PKTTC] Khong chon duoc doi tuong TEXT nao.") (setq ok nil))
      )
    )
  )

  (if ok
    (progn
      (setq txtlist '() i 0)
      (repeat (sslength ss)
        (setq ent (ssname ss i)
              entdata (entget ent)
              txtval (if (= (cdr (assoc 0 entdata)) "MTEXT")
                       (t2x-mclean (cdr (assoc 1 entdata)))
                       (cdr (assoc 1 entdata))))
        (if (null txtval) (setq txtval ""))
        (setq pt (cdr (assoc 10 entdata))
              txtlist (cons (list txtval (car pt) (cadr pt)) txtlist)
              i (1+ i))
      )
      (setq all-y (mapcar 'caddr txtlist)
            row-tol (max 2.0 (/ (- (apply 'max all-y) (apply 'min all-y) 0.001) (max 1 (length txtlist))))
            txtlist (vl-sort txtlist '(lambda (a b) (> (caddr a) (caddr b))))
            row-idx 1 prev-y nil sorted-list '())
      (foreach item txtlist
        (setq cy (caddr item))
        (if (or (null prev-y) (> (abs (- cy prev-y)) row-tol))
          (progn (if prev-y (setq row-idx (1+ row-idx))) (setq prev-y cy))
        )
        (setq sorted-list (cons (list (car item) (cadr item) cy row-idx) sorted-list))
      )
      (setq sorted-list (reverse sorted-list)
            num-rows row-idx
            final-list '()
            ri 1)
      (repeat num-rows
        (setq row-items (vl-remove-if-not '(lambda (x) (= (nth 3 x) ri)) sorted-list)
              row-items (vl-sort row-items '(lambda (a b) (< (cadr a) (cadr b))))
              ci 1)
        (foreach item row-items
          (setq final-list (cons (list ri ci (car item)) final-list)
                ci (1+ ci))
        )
        (setq ri (1+ ri))
      )
      (setq final-list (reverse final-list)
            last-row (t2x-last-row xl-ws)
            start-row (1+ last-row)
            count-written 0
            err-count 0)
      (foreach rec final-list
        (setq r-acad (nth 0 rec)
              c-acad (nth 1 rec)
              tval   (if (nth 2 rec) (nth 2 rec) "")
              xl-row (+ start-row (- r-acad 1))
              col-name (t2x-colname c-acad)
              addr (strcat col-name (itoa xl-row))
              write-ok
                (vl-catch-all-apply
                  '(lambda ()
                    (setq rng (vlax-get-property xl-ws "Range" addr))
                    (if (= write-mode 1)
                      (vlax-put-property rng "Value2" tval)
                      (vlax-put-property rng "FormulaLocal" tval)
                    )
                  )
                  nil
                )
        )
        (if (vl-catch-all-error-p write-ok)
          (setq err-count (1+ err-count))
          (setq count-written (1+ count-written))
        )
      )
      (princ (strcat "\n[PKTTC] HOAN THANH: " (itoa count-written) " o thanh cong, " (itoa err-count) " loi. Dong " (itoa start-row) " -> " (itoa (+ start-row num-rows -1))))
    )
  )

  (if (and xl-app (not (vl-catch-all-error-p xl-app)))
    (vl-catch-all-apply '(lambda () (vlax-put-property xl-app "DisplayAlerts" :vlax-true)) nil)
  )
  (pk:end)
  (princ)
)

(defun t2x-colname ( n / name d q )
  (setq name "")
  (while (> n 0)
    (setq d (- n 1) q (/ d 26)
          name (strcat (chr (+ 65 (- d (* q 26)))) name)
          n q)
  )
  name
)

(defun t2x-last-row ( ws / ur ur-row ur-cnt last-r r cval )
  (setq ur (vl-catch-all-apply '(lambda () (vlax-get-property ws "UsedRange")) nil))
  (if (or (null ur) (vl-catch-all-error-p ur))
    (setq ur-row 1 ur-cnt 0)
    (progn
      (setq ur-row (vl-catch-all-apply '(lambda () (vlax-get-property ur "Row")) nil))
      (if (or (null ur-row) (vl-catch-all-error-p ur-row)) (setq ur-row 1))
      (setq ur-cnt (vl-catch-all-apply '(lambda () (vlax-get-property (vlax-get-property ur "Rows") "Count")) nil))
      (if (or (null ur-cnt) (vl-catch-all-error-p ur-cnt)) (setq ur-cnt 0))
    )
  )
  (setq last-r (+ ur-row ur-cnt -1)
        r last-r)
  (while (and (> r 0)
    (progn
      (setq cval (vl-catch-all-apply '(lambda () (vlax-get-property (vlax-get-property ws "Range" (strcat "A" (itoa r))) "Value2")) nil))
      (or (vl-catch-all-error-p cval) (null cval) (equal cval "") (eq cval :vlax-null))))
    (setq r (1- r))
  )
  (max 0 r)
)

(defun t2x-mclean ( s / r p1 p2 )
  (setq r (if (and s (= (type s) 'STR)) s ""))
  (setq r (vl-string-subst " " "\\P" r)
        r (vl-string-subst " " "\\p" r)
        r (vl-string-subst "" "{" r)
        r (vl-string-subst "" "}" r))
  (while (and (> (strlen r) 0)
              (setq p1 (vl-string-search "\\" r))
              (setq p2 (vl-string-search ";" r p1))
              (< (- p2 p1) 40))
    (setq r (strcat (substr r 1 p1) (substr r (+ p2 2))))
  )
  (vl-string-trim " " r)
)
(princ)
