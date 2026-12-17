;; In Preview de copy hinh tu CAD sang Excel
(defun C:INP ( / pt1 pt2 )
  (pk:begin "INP" '("CMDECHO" "OSMODE") nil nil)
  (setvar "CMDECHO" 0)
  (setvar "OSMODE" 1)
  (setq pt1 (getpoint "\nSpecify first corner point: "))
  (if pt1 (setq pt2 (getpoint pt1 "\nSpecify opposite corner point: ")))
  (if (and pt1 pt2)
    (progn
      (setvar "OSMODE" 0)
      (vl-cmdf "_.-PLOT"
        "yes" "" "" "" "" "" ""
        "W" pt1 pt2
        "Fit" "Center" "Y" "" "Y" "" "N" "Y" "N"
      )
      (vl-cmdf "_.PREVIEW")
    )
  )
  (pk:end)
  (princ)
)
(princ)
