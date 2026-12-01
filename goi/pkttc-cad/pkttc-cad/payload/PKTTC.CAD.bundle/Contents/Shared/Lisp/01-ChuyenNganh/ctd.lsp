;; ======================================================================================================================
;; ctd.lsp - Copy tang giam gia tri so trong Text/Mtext (Doan Van Ha CADVIET)
;; Da bo sung pk:begin/pk:end, kiem tra nil & cuc bo hoa bien (2026-12-01)
;; ======================================================================================================================
(vl-load-com)

(defun CHIA3 ( str / trai phai lstt lstn )
  (setq lstt (vl-string->list str)
        lstn (reverse lstt)
        trai nil
        phai nil)
  (while lstt
    (cond
      ((or (< (car lstt) 48) (> (car lstt) 57))
        (setq trai (cons (car lstt) trai) lstt (cdr lstt)))
      (T (setq lstt nil))
    )
  )
  (while lstn
    (cond
      ((or (< (car lstn) 48) (> (car lstn) 57))
        (setq phai (cons (car lstn) phai) lstn (cdr lstn)))
      (T (setq lstn nil))
    )
  )
  (list
    (vl-list->string (reverse trai))
    (if (= (strlen str) (strlen (vl-list->string (reverse trai))))
      ""
      (vl-string-right-trim (vl-list->string phai) (vl-string-left-trim (vl-list->string trai) str))
    )
    (if (= (strlen str) (strlen (vl-list->string (reverse trai))))
      ""
      (vl-list->string phai)
    )
  )
)

(defun THEM0 ( strt strs / m posT posS )
  (setq posT (cond ((setq m (vl-string-position (ascii ".") strt)) m) ((strlen strt)))
        posS (cond ((setq m (vl-string-position (ascii ".") strs)) m) ((strlen strs))))
  (while (> (- posT posS) 0)
    (setq strs (strcat "0" strs)
          posS (1+ posS))
  )
  strs
)

(defun C:CTD ( / dsdt dt dt1 dt2 p1 p2 x ds daup giaso n ed etype )
  (pk:begin "CTD" '("CMDECHO" "OSMODE") T nil)
  (setvar "CMDECHO" 0)
  (setq giaso (getreal "\nGia s\U+1ED1 t\U+0103ng/ gi\U+1EA3m: "))
  (if giaso
    (progn
      (princ "\nCh\U+1ECDn c\U+00E1c \U+0111\U+1ED1i t\U+01B0\U+1EE3ng c\U+1EA7n Copy t\U+0103ng/ gi\U+1EA3m: ")
      (setq dt (ssget))
    )
  )
  (if (and giaso dt (setq p1 (getpoint "\n\U+0110i\U+1EC3m g\U+1ED1c: ")))
    (progn
      (setq dsdt (vl-remove-if 'listp (mapcar 'cadr (ssnamex dt)))
            dt1  dt
            x    1
            dt2  nil)
      (foreach n dsdt
        (setq ed (entget n) etype (cdr (assoc 0 ed)))
        (if (and (or (= "TEXT" etype) (= "MTEXT" etype))
                 (wcmatch (cdr (assoc 1 ed)) "*#*"))
          (setq dt2 n)
        )
      )
      (if (and dt2 (> (length dsdt) 1))
        (setq dt1 (ssdel dt2 dt1))
        (if dt2 (setq dt1 nil))
      )
      (while (setq p2 (getpoint p1 "\n\U+0110i\U+1EC3m \U+0111\U+1EBFn: "))
        (if dt2
          (progn
            (vl-cmdf "_.COPY" dt2 "" "_non" p1 "_non" p2)
            (setq ds (CHIA3 (cdr (assoc 1 (entget dt2))))
                  daup 0)
            (entmod
              (subst
                (cons 1 (strcat (car ds) (THEM0 (cadr ds) (rtos (+ (atof (cadr ds)) (* x giaso)) 2 daup)) (caddr ds)))
                (assoc 1 (entget (entlast)))
                (entget (entlast))
              )
            )
            (entupd (entlast))
            (setq x (1+ x))
          )
        )
        (if dt1
          (vl-cmdf "_.COPY" dt1 "" "_non" p1 "_non" p2)
        )
      )
    )
  )
  (pk:end)
  (princ)
)
(princ)
