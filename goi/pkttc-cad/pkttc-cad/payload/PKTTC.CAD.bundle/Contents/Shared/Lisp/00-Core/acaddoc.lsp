;; ======================================================================================================================
;; AutoCAD Document Startup Hook (acaddoc.lsp) - PKTTC PT-CAD Workspace
;; Tu dong nap bo AutoLoadPKTTC_QLDA.lsp khi mo bat ky ban ve nao (khong chen TMPT.DWG cu, khong hardcode duong dan)
;; ======================================================================================================================
(vl-load-com)

;; Dong bo Registry Startup Suite neu tim thay AutoLoadPKTTC_QLDA.lsp trong Support Path
(if (and (findfile "AutoLoadPKTTC_QLDA.lsp")
         (not (vl-catch-all-error-p (vl-catch-all-apply 'vlax-product-key nil)))
         (getvar "CPROFILE"))
  (vl-catch-all-apply
    'vl-registry-write
    (list
      (strcat "HKEY_CURRENT_USER\\" (vlax-product-key) "\\Profiles\\" (getvar "CPROFILE") "\\Dialogs\\Appload\\Startup")
      "1Startup"
      (findfile "AutoLoadPKTTC_QLDA.lsp")
    )
  )
)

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
