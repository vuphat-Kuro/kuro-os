(vl-load-com)
;; QF1 - Chon nhanh Block cung EffectiveName (da bo sung pk:begin/pk:end & kiem tra nil)

(defun LM:SelectIf ( msg pred func keyw / sel )
  (setq pred (eval pred))
  (while
    (progn
      (setvar 'ERRNO 0)
      (if keyw (apply 'initget keyw))
      (setq sel (func msg))
      (cond
        ((= 7 (getvar 'ERRNO)) (princ "\nMissed, Try again."))
        ((eq 'STR (type sel)) nil)
        ((vl-consp sel) (if (and pred (not (pred sel))) (princ "\nInvalid Object Selected.")))
      )
    )
  )
  sel
)

(defun List-to-ss ( lst / ss item )
  (setq ss (ssadd))
  (foreach item lst
    (or (= (type item) 'ENAME)
        (setq item (vlax-vla-object->ename item)))
    (setq ss (ssadd item ss))
  )
  ss
)

(defun laytenblock ( ent / obj blk_name )
  (setq obj (vlax-ename->vla-object ent))
  (if (not (vl-catch-all-error-p (setq blk_name (vl-catch-all-apply 'vla-get-EffectiveName (list obj)))))
    blk_name
    (vla-get-Name obj)
  )
)

(defun ss->lst ( ss / )
  (if ss
    (vl-remove-if 'listp (mapcar 'cadr (ssnamex ss)))
  )
)

(defun C:QF1 ( / sel ent1 ss ssblc tenblmau )
  (pk:begin "QF1" '("ERRNO") nil nil)
  (setq sel (LM:SelectIf "\nCh\U+1ECDn Block \U+0111\U+1ED9ng m\U+1EABu: "
              '(lambda ( x ) (eq "INSERT" (cdr (assoc 0 (entget (car x))))))
              entsel nil))
  (if (and sel (setq ent1 (car sel)))
    (progn
      (setq tenblmau (laytenblock ent1))
      (princ "\nQu\U+00E9t v\U+00F9ng c\U+1EA7n ch\U+1ECDn c\U+00E1c \U+0111\U+1ED1i t\U+01B0\U+1EE3ng Block: ")
      (if (setq ss (ss->lst (ssget '((0 . "INSERT")))))
        (progn
          (setq ssblc (List-to-ss (vl-remove-if-not '(lambda ( x ) (= (laytenblock x) tenblmau)) ss)))
          (sssetfirst nil ssblc)
        )
      )
    )
  )
  (pk:end)
  (princ)
)
(princ)
