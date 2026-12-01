(vl-load-com)
;; ======================================================================================================================
;; Setmono.lsp - Chuyen chat luong in OLE2FRAME sang Monochrome (co kiem tra nil & pk:begin/pk:end)
;; ======================================================================================================================
(defun c:setmono ( / intIdx intLen intQlt objOle ss lstFltr )
  (pk:begin "SETMONO" '("CMDECHO") T nil)
  (setq intIdx  0
        intLen  0
        intQlt  0
        lstFltr (list (cons 0 "OLE2FRAME"))
        ss      (ssget "_I" lstFltr)
  )
  (if (null ss)
    (progn
      (princ "\nSelect OLE object(s) to reduce print quality: ")
      (setq ss (ssget lstFltr))
    )
  )
  (if ss
    (progn
      (setq intLen (sslength ss))
      (while (< intIdx intLen)
        (setq objOle (vlax-ename->vla-object (ssname ss intIdx))
              intIdx (1+ intIdx))
        (vl-catch-all-apply 'vla-Put-OlePlotQuality (list objOle intQlt))
        (vl-catch-all-apply 'vlax-release-object (list objOle))
      )
      (princ (strcat "\n" (itoa intLen) " OLE object(s) set to Monochrome plot quality."))
    )
    (princ "\n[PKTTC] Khong co doi tuong OLE2FRAME nao duoc chon.")
  )
  (pk:end)
  (princ)
)
(princ)
