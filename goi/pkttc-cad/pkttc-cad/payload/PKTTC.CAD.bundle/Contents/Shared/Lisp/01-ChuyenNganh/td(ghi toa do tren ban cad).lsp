;; free lisp from cadviet.com
;; GHI TOA DO CAC DIEM VA THONG KE THANH BANG
;; Da sua dong --- thieu dau ;, cuc bo hoa bien, kiem tra nil & pk:begin/pk:end (2026-12-01)
;;----------------------------------------------------------------------------------------------------------------------
(defun C:td ( / diem PT1 PT2 PT3 tapx tapy stt k x y xx yy h n di kc ten
                C PT PTX PTY PTD PTC N p1 p2 p3 p4 p11 p22 p33 L1 L2 L11 L22
                TB LC RC tstt )
  (pk:begin "TD" '("CMDECHO" "OSMODE") T nil)
  (setvar "CMDECHO" 0)
  (setq tapx '()
        tapy '()
        stt  '()
        k    0
        di   0.0)
  (initget 6)
  (setq h (getreal "\nNhap chieu cao chu <2.5>: "))
  (if (or (null h) (<= h 0.0)) (setq h 2.5))
  (setq ten (getstring "\nNhap ten diem <M>: "))
  (if (or (null ten) (= ten "")) (setq ten "M"))

  (while (setq diem (getpoint "\nChon cac vi tri co toa do can ghi (Enter de xuat bang): "))
    (setq PT1  (list (+ (* 3.0 h) (car diem)) (+ (* 3.0 h) (cadr diem)))
          PT2  (list (car PT1) (- (cadr PT1) (+ 1.0 h)))
          x    (rtos (car diem) 2 4)
          y    (rtos (cadr diem) 2 4)
          tapx (append tapx (list x))
          tapy (append tapy (list y))
          k    (1+ k)
          N    (strcat ten (itoa k))
          stt  (append stt (list N))
    )
    (setvar "OSMODE" 0)
    (vl-cmdf "_.TEXT" "_J" "_BL" "_non" PT1 h 0 x)
    (setq TB  (textbox (entget (entlast)))
          LC  (car TB)
          RC  (cadr TB)
          di  (max di (distance LC RC))
          PT3 (polar PT1 0 (+ di h))
          C   (polar PT3 0 (* 1.5 h))
    )
    (vl-cmdf "_.TEXT" "_non" PT2 h 0 y
             "_.PLINE" "_non" diem "_non" PT1 "_non" PT3 ""
             "_.CIRCLE" "_non" (polar PT3 0 (* 1.8 h)) (* 1.8 h)
             "_.TEXT" "_M" "_non" (polar PT3 0 (* 1.8 h)) h 0 N)
  )

  ;; Tao bang thong ke neu da chon it nhat 1 diem
  (if (and (> k 0) (> di 0.0) (setq PT (getpoint "\nChon vi tri dat bang: ")))
    (progn
      (setq kc  (* 2.0 di)
            PTC (list (+ (* 2.0 kc) di (car PT)) (cadr PT))
            p1  (list (car PT)  (+ (cadr PT)  (* 2.0 h)))
            p2  (list (car PTC) (+ (cadr PTC) (* 2.0 h)))
            p3  (list (car p1)  (+ (cadr p1)  (* 2.0 h)))
            p4  (list (car p2)  (+ (cadr p2)  (* 2.0 h)))
            PTD (list (+ (/ di 2.0) (car PT))  (+ h (cadr PT)))
            PTX (list (+ di (/ di 2.0) (car PTD)) (cadr PTD))
            PTY (list (+ kc (car PTX)) (cadr PTX))
            p11 (list (+ (/ di 2.0) (car p1))  (+ h (cadr p1)))
            p22 (list (+ di (/ di 2.0) (car p11)) (cadr p11))
            p33 (list (+ kc (car p22)) (cadr p22))
            L1  (list (+ di (car p3)) (cadr p3))
            L2  (list (+ kc (car L1)) (cadr L1))
            n   (length tapx)
            k   0)
      (setvar "OSMODE" 0)
      (vl-cmdf "_.LINE" "_non" p1 "_non" p2 ""
               "_.TEXT" "_J" "_M" "_non" p11 h 0 "STT"
               "_.TEXT" "_J" "_M" "_non" p22 h 0 "Toa do X"
               "_.TEXT" "_J" "_M" "_non" p33 h 0 "Toa do Y"
               "_.LINE" "_non" p3 "_non" p4 "")
      (while (< k n)
        (setq xx   (nth k tapx)
              yy   (nth k tapy)
              tstt (nth k stt))
        (vl-cmdf "_.TEXT" "_J" "_M" "_non" PTD h 0 tstt
                 "_.TEXT" "_J" "_M" "_non" PTX h 0 xx
                 "_.TEXT" "_J" "_M" "_non" PTY h 0 yy
                 "_.LINE" "_non" PT "_non" PTC "")
        (setq PT  (list (car PT)  (- (cadr PT)  (* 2.0 h)))
              PTC (list (+ (* 2.0 kc) di (car PT)) (cadr PT))
              PTD (list (+ (/ di 2.0) (car PT))  (+ h (cadr PT)))
              PTX (list (+ di (/ di 2.0) (car PTD)) (cadr PTD))
              PTY (list (+ kc (car PTX)) (cadr PTX))
              k   (1+ k))
      )
      (setq PT  (list (car PT)  (+ (cadr PT)  (* 2.0 h)))
            PTC (list (+ (* 2.0 kc) di (car PT)) (cadr PT))
            L11 (list (+ di (car PT)) (cadr PT))
            L22 (list (+ kc (car L11)) (cadr L11)))
      (vl-cmdf "_.LINE" "_non" p3 "_non" PT ""
               "_.LINE" "_non" p4 "_non" PTC ""
               "_.LINE" "_non" L1 "_non" L11 ""
               "_.LINE" "_non" L2 "_non" L22 "")
      (prompt "\n[PKTTC TD] Da xuat xong bang toa do.")
    )
  )
  (pk:end)
  (princ)
)
(princ)
