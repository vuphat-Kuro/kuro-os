(vl-load-com)
;; ======================================================================================================================
;; CLL chon line theo chieu dai.lsp - Da sua loi cu phap end), xoa NBSP, bo sung pk:begin/pk:end (2026-12-01)
;; ======================================================================================================================
(defun c:CLL ( / max_len ss i ent ed p1 p2 len count ss_filtered )
  (pk:begin "CLL" '("CMDECHO") nil nil)
  (setvar "CMDECHO" 0)

  (initget 4)
  (setq max_len (getreal "\nNh\U+1EADp chi\U+1EC1u d\U+00E0i t\U+1ED1i \U+0111a c\U+1EE7a \U+0111\U+01B0\U+1EDDng LINE: "))
  (if (and max_len (>= max_len 0.0))
    (progn
      (princ "\nQu\U+00E9t ch\U+1ECDn c\U+00E1c \U+0111\U+01B0\U+1EDDng LINE c\U+1EA7n ki\U+1EC3m tra...")
      (setq ss (ssget '((0 . "LINE"))))
      (if ss
        (progn
          (setq ss_filtered (ssadd)
                i 0
                count 0)
          (while (< i (sslength ss))
            (setq ent (ssname ss i)
                  ed  (entget ent)
                  p1  (cdr (assoc 10 ed))
                  p2  (cdr (assoc 11 ed))
                  len (distance p1 p2))
            (if (<= len max_len)
              (progn
                (ssadd ent ss_filtered)
                (setq count (1+ count))
              )
            )
            (setq i (1+ i))
          )
          (if (> count 0)
            (progn
              (sssetfirst nil ss_filtered)
              (princ (strcat "\n\U+0110\U+00E3 t\U+00ECm th\U+1EA5y v\U+00E0 ch\U+1ECDn " (itoa count) " \U+0111\U+01B0\U+1EDDng LINE c\U+00F3 chi\U+1EC1u d\U+00E0i <= " (rtos max_len 2 3)))
            )
            (princ "\nKh\U+00F4ng t\U+00ECm th\U+1EA5y \U+0111\U+01B0\U+1EDDng LINE n\U+00E0o th\U+1ECFa m\U+00E3n \U+0111i\U+1EC1u ki\U+1EC7n.")
          )
        )
        (princ "\nKh\U+00F4ng c\U+00F3 \U+0111\U+01B0\U+1EDDng LINE n\U+00E0o \U+0111\U+01B0\U+1EE3c ch\U+1ECDn.")
      )
    )
  )
  (pk:end)
  (princ)
)

(princ "\n[PKTTC] Da nap lenh CLL (loc chon LINE theo chieu dai).")
(princ)
