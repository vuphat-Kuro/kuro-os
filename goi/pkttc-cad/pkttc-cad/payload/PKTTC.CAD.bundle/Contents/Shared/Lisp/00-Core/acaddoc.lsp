;; ======================================================================================================================
;; AutoCAD Document Startup Hook (acaddoc.lsp) - PKTTC PT-CAD Workspace
;; Tu dong nap bo AutoLoadPKTTC_QLDA.lsp khi mo bat ky ban ve nao (khong chen TMPT.DWG cu, khong hardcode duong dan)
;; ======================================================================================================================
(vl-load-com)

;; (Da bo doan ghi Registry Startup Suite: ghi de muc 1Startup cua nguoi dung o moi lan mo ban ve. Bundle tu nap qua ApplicationPlugins.)

;; Nap truc tiep bo AutoLISP 3 Tang neu chua nap trong ban ve hien hanh
(if (not (boundp '*PKTTC_DOC_INIT_DONE*))
  (cond
    ((findfile "00-Core\\AutoLoadPKTTC_QLDA.lsp")
      (load (findfile "00-Core\\AutoLoadPKTTC_QLDA.lsp"))
    )
    ((findfile "AutoLoadPKTTC_QLDA.lsp")
      (load (findfile "AutoLoadPKTTC_QLDA.lsp"))
    )
  )
)
(princ)
