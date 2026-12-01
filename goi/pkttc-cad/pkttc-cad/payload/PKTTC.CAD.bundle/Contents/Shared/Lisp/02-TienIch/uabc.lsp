(defun LM:SentenceCaseTCVN3 ( s / lst result upper-next )
  (setq lst (vl-string->list s)
        result '()
        upper-next T)
  (foreach ch lst
    (cond
      ((or (= ch 46) (= ch 45))
        (setq result (append result (list ch)) upper-next T))
      ((and upper-next (= ch 32))
        (setq result (append result (list ch))))
      ((and upper-next (= ch 174))
        (setq result (append result (list 167)) upper-next nil))
      ((and upper-next (>= ch 97) (<= ch 122))
        (setq result (append result (list (- ch 32))) upper-next nil))
      (upper-next
        (setq result (append result (list ch)) upper-next nil))
      (T
        (setq result (append result (list ch))))
    )
  )
  (vl-list->string result)
)

(defun C:UABC ( / ss i ent text newtext ed )
  (pk:begin "UABC" '() T nil)
  (setq ss (ssget "_:L" '((0 . "TEXT,MTEXT"))))
  (if ss
    (progn
      (setq i 0)
      (while (< i (sslength ss))
        (setq ent  (ssname ss i)
              ed   (entget ent)
              text (cdr (assoc 1 ed))
              i    (1+ i))
        (if text
          (progn
            (setq newtext (LM:SentenceCaseTCVN3 text))
            (entmod (subst (cons 1 newtext) (assoc 1 ed) ed))
          )
        )
      )
    )
  )
  (pk:end)
  (princ)
)
(princ)
