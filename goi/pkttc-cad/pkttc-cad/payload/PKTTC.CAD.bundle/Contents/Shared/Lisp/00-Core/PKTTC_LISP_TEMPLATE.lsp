;; ======================================================================================================================
;; TEN CHUONG TRINH: <TenChuongTrinh>.lsp
;; LENH KHOI TAO   : C:<LENHTAT>
;; TAC GIA         : <Ho va ten Ky su> - Phong Ky thuat - Thi cong (Phuong Thanh Tranconsin)
;; PHIEN BAN       : v2.0 (2026-12-01 - Tich hop Hat nhan 000_PKTTC_Runtime.lsp & Chuan PT-CAD STANDARD)
;; MO TA CHUC NANG : <Mo ta ngan gon cong nang cua lisp>
;; QUY CHUAN AP DUNG:
;;   - Bat loi & Hoan tac toan ven: (pk:begin ...) / (pk:end) tai 00-Core/000_PKTTC_Runtime.lsp
;;   - Layer chuan PT-CAD: AN-TEXT, AN-TITLE-TXT, AN-DIM, AN-HATCH, AN-SYMB, GN-BREAK, GN-AXIS-CL, GN-VPORT-NP
;;   - 5 TextStyle chuan PT-CAD: uv-abc, Arial Unicode MS-20, Arial Unicode MS, Arial Unicode MS-35, Arial Unicode MS-50
;; ======================================================================================================================

(vl-load-com)

(defun PKTTC:SetLayerByKind ( ent kind / lay obj )
  (setq lay (pk:layer-for kind))
  (if (and ent (tblsearch "LAYER" lay))
    (progn
      (setq obj (vlax-ename->vla-object ent))
      (vl-catch-all-apply 'vla-put-Layer (list obj lay))
      (vl-catch-all-apply 'vla-put-Color (list obj 256))
    )
  )
)

(defun c:TENLENH ( / ss idx ent pt1 pt2 )
  ;; Khoi tao ngu canh bao toan trang thai + UndoMark + UCS an toan
  (pk:begin "TENLENH" '("CLAYER" "CMDECHO" "OSMODE" "ORTHOMODE" "TEXTSTYLE") T nil)
  (setvar "CMDECHO" 0)

  ;; Logic chuyen mon (luon kiem tra nil voi ssget / entsel / getpoint)
  (princ "\n[PKTTC] Chon doi tuong thuc thi: ")
  (if (setq ss (ssget))
    (progn
      (setq idx 0)
      (repeat (sslength ss)
        (setq ent (ssname ss idx)
              idx (1+ idx))
        ;; <Xu ly tung doi tuong tai day>
      )
      (princ (strcat "\n[PKTTC] Da xu ly " (itoa idx) " doi tuong."))
    )
    (princ "\n[PKTTC] Da huy thao tac chon doi tuong.")
  )

  ;; Hoan tra nguyen ven trang thai ban dau & dong UndoMark
  (pk:end)
  (princ)
)

(princ "\n[PKTTC] Da nap mau lap trinh PKTTC_LISP_TEMPLATE.lsp v2.0.")
(princ)
