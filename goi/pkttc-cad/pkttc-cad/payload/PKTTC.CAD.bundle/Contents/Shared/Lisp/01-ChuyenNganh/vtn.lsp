;; ======================================================================================================================
;; vtn.lsp - Ve nhanh duong do dac len trac ngang theo goc toa do dia phuong
;; Da bo sung kiem tra nil, cuc bo hoa bien & pk:begin/pk:end (2026-12-01)
;; ======================================================================================================================
(defun c:vtn ( / esel txtEd cdtn wp Yold Ynew wp1 )
  ;; Khong ep bat UCS P vi lenh chu dich doi UCS ve goc trac ngang de ve Pline
  (pk:begin "VTN" '("CMDECHO") nil nil)
  (setq esel (entsel "\nCh\U+1ECDn TEXT cao \U+0111\U+1ED9 t\U+1EF1 nhi\U+00EAn t\U+1EA1i tim: "))
  (if (and esel (wcmatch (cdr (assoc 0 (setq txtEd (entget (car esel))))) "TEXT,MTEXT"))
    (progn
      (setq cdtn (atof (cdr (assoc 1 txtEd)))
            wp   (getpoint "\nCh\U+1ECDn \U+0111i\U+1EC3m tr\U+00EAn \U+0111\U+01B0\U+1EDDng t\U+1EF1 nhi\U+00EAn t\U+1EA1i tim tr\U+1EAFc ngang: "))
      (if wp
        (progn
          (setq Yold (cadr wp)
                Ynew (- Yold cdtn)
                wp1  (list (car wp) Ynew (if (caddr wp) (caddr wp) 0.0)))
          (vl-cmdf "_.UCS" "_N" "_non" wp1)
          (prompt "\n\U+0110\U+00E3 di chuy\U+1EC3n g\U+1ED1c to\U+1EA1 \U+0111\U+1ED9 v\U+1EC1 g\U+1ED1c \U+0111\U+1ECBa ph\U+01B0\U+01A1ng c\U+1EE7a tr\U+1EAFc ngang!\n")
          (command "_.PLINE")
          (while (> (logand (getvar "CMDACTIVE") 3) 0)
            (command pause)
          )
        )
      )
    )
    (if esel (princ "\n[PKTTC VTN] Doi tuong chon khong phai TEXT/MTEXT."))
  )
  (pk:end)
  (princ)
)
(princ)
