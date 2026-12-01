(defun LM:ReplaceSubstrings ( s / )
  (setq s (vl-string-subst "- \U+0110" "- \U+0111" s))
  (setq s (vl-string-subst ". \U+0110" ". \U+0111" s))
  (setq s (vl-string-subst "- \U+00D4" "- \U+00F4" s))
  (setq s (vl-string-subst ". \U+00D4" ". \U+00F4" s))
  s
)

(defun LM:SentenceCase ( s / f )
  (vl-list->string
    (mapcar
      (function
        (lambda ( a b c )
          (if (or f (= 46 a) (= 45 a))
            (progn (setq f (= 32 b)) b)
            c
          )
        )
      )
      (cons 46 (vl-string->list s))
      (vl-string->list (strcase s))
      (vl-string->list (strcase s t))
    )
  )
)

(defun C:3ut ( / ss i ent text newtext ed )
  (pk:begin "3UT" '() T nil)
  (setq ss (ssget "_:L" '((0 . "TEXT,MTEXT"))))
  (if ss
    (progn
      (setq i 0)
      (while (< i (sslength ss))
        (setq ent (ssname ss i)
              ed  (entget ent)
              text (cdr (assoc 1 ed))
              i (1+ i))
        (if text
          (progn
            (setq text    (LM:ReplaceSubstrings text)
                  newtext (LM:SentenceCase text))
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
