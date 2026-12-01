;; ======================================================================================================================
;; AutoLoadAllLisps.lsp - Tep tuong thich chuyen tiep sang 00-Core\AutoLoadPKTTC_QLDA.lsp
;; Tac gia: Kieu Linh Nghia - Phong Ky thuat - Thi cong (Phuong Thanh Tranconsin)
;; ======================================================================================================================
(vl-load-com)
(if (not (boundp '*PKTTC_QLDA_LOADED*))
  (progn
    (setq *PKTTC_QLDA_LOADED* T)
    (cond
      ((findfile "AutoLoadPKTTC_QLDA.lsp")
        (load (findfile "AutoLoadPKTTC_QLDA.lsp"))
      )
      ((findfile "00-Core\\AutoLoadPKTTC_QLDA.lsp")
        (load (findfile "00-Core\\AutoLoadPKTTC_QLDA.lsp"))
      )
      (T
        (princ "\n[PKTTC] Khong tim thay AutoLoadPKTTC_QLDA.lsp trong Support Path.")
      )
    )
  )
)
(princ)
