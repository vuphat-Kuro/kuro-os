(vl-load-com)
;; ======================================================================================================================
;; PKTTC_Loader.lsp - Bo nap tu dong AutoLISP trong PKTTC.CAD.bundle (khong can APPLOAD, khong duong dan cung)
;; ======================================================================================================================

(defun PKTTC:loader-sync-sfsp ( dirs / acadEnv str d )
  (setq acadEnv (getenv "ACAD"))
  (setq str (if acadEnv (vl-string-right-trim ";" acadEnv) ""))
  (foreach d dirs
    (setq d (vl-string-right-trim "\\" (vl-string-translate "/" "\\" d)))
    (if (and (vl-file-directory-p d)
             (not (vl-string-search (strcase d) (strcase str))))
      (setq str (if (= str "") d (strcat str ";" d)))
    )
  )
  (if (/= str "") (setenv "ACAD" (strcat str ";")))
)

(defun PKTTC:loader-resolve-lisp-dir ( / p envRoot )
  (cond
    ((setq p (findfile "PKTTC_Loader.lsp"))
      (vl-filename-directory p)
    )
    ((and (setq envRoot (getenv "APPDATA"))
          (vl-file-directory-p (strcat envRoot "\\Autodesk\\ApplicationPlugins\\PKTTC.CAD.bundle\\Contents\\Shared\\Lisp")))
      (strcat envRoot "\\Autodesk\\ApplicationPlugins\\PKTTC.CAD.bundle\\Contents\\Shared\\Lisp")
    )
    (T nil)
  )
)

(defun pk:reload-lisp ( / lispDir sharedDir coreDir pRt pAl err )
  (setq lispDir (PKTTC:loader-resolve-lisp-dir))
  (if (null lispDir)
    (princ "\n[PKTTC.CAD] Canh bao: Khong tim thay thu muc Shared\\Lisp cua bundle.\n")
    (progn
      (setq sharedDir (vl-filename-directory lispDir)
            coreDir   (strcat lispDir "\\00-Core"))
      (setq *PKTTC_BUNDLE_SHARED* sharedDir
            *PKTTC_BUNDLE_LISP*   lispDir
            *PKTTC_DOC_INIT_DONE* nil)
      (PKTTC:loader-sync-sfsp
        (list sharedDir
              (strcat sharedDir "\\Templates")
              (strcat sharedDir "\\Fonts")
              (strcat sharedDir "\\Blocks")
              lispDir
              coreDir
              (strcat lispDir "\\01-ChuyenNganh")
              (strcat lispDir "\\02-TienIch")))
      (setq pRt (strcat coreDir "\\000_PKTTC_Runtime.lsp")
            pAl (strcat coreDir "\\AutoLoadPKTTC_QLDA.lsp"))
      (if (vl-file-directory-p coreDir)
        (progn
          (if (findfile pRt)
            (if (vl-catch-all-error-p (setq err (vl-catch-all-apply 'load (list pRt))))
              (princ (strcat "\n[PKTTC.CAD] Loi nap Runtime: " (vl-catch-all-error-message err)))
            )
          )
          (if (findfile pAl)
            (if (vl-catch-all-error-p (setq err (vl-catch-all-apply 'load (list pAl))))
              (princ (strcat "\n[PKTTC.CAD] Loi nap AutoLoad: " (vl-catch-all-error-message err)))
            )
          )
        )
      )
    )
  )
  (princ)
)

(defun c:PKLISP_RELOAD ( / )
  (pk:reload-lisp)
  (princ)
)

;; Tu dong nap khi khoi dong hoac mo moi ban ve (PackageContents.xml LoadOnAutoCADStartup="True" PerDocument="True")
(if (not (boundp '*PKTTC_BUNDLE_SHARED*))
  (pk:reload-lisp)
)
(princ)
