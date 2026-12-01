;; ======================================================================================================================
;; xt_xuat_cao_do_ra_txt.lsp - Xuat toa do/noi dung TEXT ra file TXT
;; Da bo sung pk:begin/pk:end, pk:register-file, kiem tra nil & cuc bo hoa bien (2026-12-01)
;; ======================================================================================================================
(defun ss2ent ( ss / sodt index lstent ent )
  (setq sodt   (if ss (sslength ss) 0)
        index  0
        lstent nil)
  (repeat sodt
    (setq ent    (ssname ss index)
          index  (1+ index)
          lstent (cons ent lstent))
  )
  (reverse lstent)
)

(defun c:xt ( / ss fn f lst e tt p x y nd )
  (pk:begin "XT" '() nil nil)
  (setq ss (ssget '((0 . "TEXT"))))
  (if ss (setq fn (getfiled "Ten file xuat toa do: " "" "txt" 1)))
  (if (and ss fn (setq f (open fn "w")))
    (progn
      (pk:register-file f)
      (setq lst (ss2ent ss))
      (foreach e lst
        (setq tt (entget e)
              p  (cdr (assoc 10 tt))
              x  (rtos (car p) 2 4)
              y  (rtos (cadr p) 2 4)
              nd (cdr (assoc 1 tt)))
        (write-line (strcat x "\t" y "\t" nd) f)
      )
      (close f)
      (princ (strcat "\n[PKTTC XT] Da xuat " (itoa (length lst)) " text ra tep: " fn))
    )
  )
  (pk:end)
  (princ)
)
(princ)
