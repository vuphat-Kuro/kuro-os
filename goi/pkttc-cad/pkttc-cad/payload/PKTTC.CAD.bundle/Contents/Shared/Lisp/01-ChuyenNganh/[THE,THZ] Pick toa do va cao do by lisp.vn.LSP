(vl-load-com)
;; ======================================================================================================================
;; [THE,THZ] Pick toa do va cao do by lisp.vn.LSP
;; Da bo sung pk:begin/pk:end, kiem tra nil & cuc bo hoa bien trong C:THZ (2026-12-01)
;; ======================================================================================================================

(defun C:THE ( / PNT1 P1X P1Y STDX STDY COORDN COORDE PTXT )
  (pk:begin "THE" '("CMDECHO" "OSMODE") T nil)
  (setvar "CMDECHO" 0)
  (setq PNT1 (getpoint "\nPick coordinate point: "))
  (if PNT1
    (progn
      (setq P1X    (cadr PNT1)
            P1Y    (car PNT1)
            STDX   (rtos P1X 2 3)
            STDY   (rtos P1Y 2 3)
            COORDN (strcat "X=" STDX)
            COORDE (strcat "Y=" STDY)
            PTXT   (getpoint PNT1 "\nPick text location: ")
      )
      (if PTXT
        (progn
          (setvar "OSMODE" 0)
          (vl-cmdf "_.LEADER" "_non" PNT1 "_non" PTXT "" COORDE COORDN "")
        )
      )
    )
  )
  (pk:end)
  (princ)
)

(defun C:THZ ( / PNT1 P1X P1Y P1Z STDX STDY STDZ COORDN COORDE COORDZ PTXT )
  (pk:begin "THZ" '("CMDECHO" "OSMODE") T nil)
  (setvar "CMDECHO" 0)
  (setq PNT1 (getpoint "\nPick coordinate point: "))
  (if PNT1
    (progn
      (setq P1Z    (caddr PNT1)
            P1X    (cadr PNT1)
            P1Y    (car PNT1)
            STDX   (rtos P1X 2 3)
            STDY   (rtos P1Y 2 3)
            STDZ   (rtos P1Z 2 3)
            COORDN (strcat "X=" STDX)
            COORDE (strcat "Y=" STDY)
            COORDZ (strcat "h=" STDZ)
            PTXT   (getpoint PNT1 "\nPick text location: ")
      )
      (if PTXT
        (progn
          (setvar "OSMODE" 0)
          (vl-cmdf "_.LEADER" "_non" PNT1 "_non" PTXT "" COORDE COORDN COORDZ "")
        )
      )
    )
  )
  (pk:end)
  (princ)
)
(princ)
