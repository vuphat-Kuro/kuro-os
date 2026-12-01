;; ============================================================
;; TongDienTich.lsp - Lenh: TDT, TDTDEC, TONGDIENTICH
;; Da bo sung pk:begin/pk:end, bo (exit) gay loi abort, kiem tra nil (2026-12-01)
;; ============================================================
(vl-load-com)

(if (not (boundp '*TDT_DEC*)) (setq *TDT_DEC* nil))

(defun C:TDT ( / ss i ent entdata etype area totalArea
                 esel txtEnt txtData txtType strArea
                 oldVal newVal decStr dec )
  (defun fmtNum ( val d )
    (rtos val 2 d)
  )

  (pk:begin "TDT" '("CMDECHO") T nil)
  (setq totalArea 0.0)
  (princ "\n=== TINH TONG DIEN TICH POLYLINE ===")
  (princ "\nChon cac Polyline khep kin (Enter de ket thuc): ")
  (setq ss (ssget '((0 . "LWPOLYLINE,POLYLINE"))))

  (if (null ss)
    (princ "\n[PKTTC TDT] Khong co doi tuong nao duoc chon.")
    (progn
      (setq i 0)
      (repeat (sslength ss)
        (setq ent     (ssname ss i)
              entdata (entget ent)
              etype   (cdr (assoc 0 entdata))
              i       (1+ i))
        (if (or (= etype "LWPOLYLINE") (= etype "POLYLINE"))
          (if (= (logand (cdr (assoc 70 entdata)) 1) 1)
            (progn
              (setq area (vl-catch-all-apply 'vlax-curve-getArea (list ent)))
              (if (and area (not (vl-catch-all-error-p area)))
                (setq totalArea (+ totalArea (abs area)))
                (princ (strcat "\n  [Bo qua] Khong lay duoc dien tich - handle: " (cdr (assoc 5 entdata))))
              )
            )
            (princ (strcat "\n  [Bo qua] Polyline chua khep kin - handle: " (cdr (assoc 5 entdata))))
          )
        )
      )

      (if (null *TDT_DEC*)
        (progn
          (setq decStr (getstring "\nNhap so chu so thap phan [Enter = 2]: "))
          (if (or (null decStr) (= decStr ""))
            (setq *TDT_DEC* 2)
            (progn
              (setq *TDT_DEC* (atoi decStr))
              (if (< *TDT_DEC* 0) (setq *TDT_DEC* 2))
            )
          )
          (princ (strcat "\n  -> Da luu: so chu so thap phan = " (itoa *TDT_DEC*) " (dung lenh TDTDEC de doi)"))
        )
        (princ (strcat "\n  -> Dang dung so chu so thap phan = " (itoa *TDT_DEC*) " (dung lenh TDTDEC de doi)"))
      )
      (setq dec *TDT_DEC*
            strArea (fmtNum totalArea dec))
      (princ (strcat "\nTong dien tich: " strArea " (don vi binh phuong cua ban ve)"))

      (princ "\nChon doi tuong TEXT hoac MTEXT can thay the gia tri: ")
      (setq esel (entsel))
      (if (and esel (setq txtEnt (car esel)))
        (progn
          (setq txtData (entget txtEnt)
                txtType (cdr (assoc 0 txtData)))
          (cond
            ((or (= txtType "TEXT") (= txtType "MTEXT"))
              (setq oldVal (cdr (assoc 1 txtData))
                    newVal strArea)
              (entmod (subst (cons 1 newVal) (assoc 1 txtData) txtData))
              (entupd txtEnt)
              (princ (strcat "\n[OK] Da thay " txtType ": \"" oldVal "\" -> \"" newVal "\""))
            )
            (T (princ (strcat "\n[Loi] Doi tuong khong phai TEXT/MTEXT (" txtType ").")))
          )
        )
        (princ "\n[PKTTC TDT] Khong chon duoc text.")
      )
    )
  )
  (pk:end)
  (princ)
)

(defun C:TDTDEC ( / decStr newDec )
  (princ (strcat "\nGia tri hien tai: so chu so thap phan = " (if *TDT_DEC* (itoa *TDT_DEC*) "chua dat")))
  (setq decStr (getstring "\nNhap so chu so thap phan moi [Enter = 2]: "))
  (if (or (null decStr) (= decStr ""))
    (setq newDec 2)
    (progn
      (setq newDec (atoi decStr))
      (if (< newDec 0) (setq newDec 2))
    )
  )
  (setq *TDT_DEC* newDec)
  (princ (strcat "\n[OK] Da cap nhat: so chu so thap phan = " (itoa *TDT_DEC*) "\n"))
  (princ)
)

(defun C:TONGDIENTICH () (C:TDT))
(princ)
