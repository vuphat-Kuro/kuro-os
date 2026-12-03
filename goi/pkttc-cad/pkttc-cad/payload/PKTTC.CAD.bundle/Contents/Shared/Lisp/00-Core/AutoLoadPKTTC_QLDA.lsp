(vl-load-com)
;; (acet-load-expresstools) ; AutoCAD 2025+
(vl-catch-all-apply 'load (list "acetutil"))
;; Fallback autoload cho accoreconsole / phien AutoCAD chua nap acad20xxdoc.lsp
(if (not autoload)
  (defun autoload ( fname cmds / cmd )
    (foreach cmd cmds
      (eval (list 'defun (read (strcat "c:" cmd)) '( / ) (list 'load fname) (list (read (strcat "c:" cmd)))))
    )
  )
)

;; ======================================================================================================================
;; BO NAP TU DONG HE THONG AUTOLISP PKTTC - WORKSPACE QLDA (AutoLoadPKTTC_QLDA.lsp)
;; Phien ban: v2.1 (2026-12-01) - Tich hop Hat nhan Runtime 000_PKTTC_Runtime.lsp & Chuan PT-CAD STANDARD
;; Tac gia goc: Kieu Linh Nghia - Pho phong Ky thuat - Thi cong (Phuong Thanh Tranconsin)
;; ======================================================================================================================

;; 1. Ham dong bo danh sach thu muc vao Support File Search Path (ACAD) khong trung lap
(defun PKTTC:sync-sfsp ( dirs / acadEnv str d )
  (setq acadEnv (getenv "ACAD"))
  (setq str (if acadEnv (vl-string-right-trim ";" acadEnv) ""))
  (setq dirs (mapcar '(lambda ( x ) (vl-string-right-trim "\\" (vl-string-translate "/" "\\" x))) dirs))
  (setq dirs (vl-remove-if-not 'vl-file-directory-p dirs))
  (foreach d dirs
    (if (not (vl-string-search (strcase d) (strcase str)))
      (setq str (if (= str "") d (strcat str ";" d)))
    )
  )
  (if (/= str "") (setenv "ACAD" (strcat str ";")))
)

;; 2. Ham lay thu muc cha N cap tu 1 duong dan thu muc
(defun PKTTC:parent-dir ( dir levels / pos )
  (setq dir (vl-string-right-trim "\\" (vl-string-translate "/" "\\" dir)))
  (repeat levels
    (if (setq pos (vl-string-position (ascii "\\") dir nil T))
      (setq dir (substr dir 1 pos))
    )
  )
  dir
)

;; 3. Ham quet de quy tat ca cac thu muc con cua 1 thu muc me
(defun PKTTC:get-subdirs-rec ( dir / subdirs result d subpath )
  (setq dir (vl-string-right-trim "\\" (vl-string-translate "/" "\\" dir)))
  (setq result (list dir))
  (setq subdirs (vl-directory-files dir nil -1))
  (if subdirs
    (progn
      (setq subdirs (vl-remove "." (vl-remove ".." subdirs)))
      (foreach d subdirs
        (setq subpath (strcat dir "\\" d))
        (if (vl-file-directory-p subpath)
          (setq result (append result (PKTTC:get-subdirs-rec subpath)))
        )
      )
    )
  )
  result
)

;; 3b. Them thu muc bang net in vao PrinterStyleSheetDir (giu nguyen cac thu muc nguoi dung da co)
(defun PKTTC:add-ctb-dir ( dir / old dn )
  (if (and dir (vl-file-directory-p dir))
    (progn
      (setq dn  (vl-string-right-trim "\\" (vl-string-translate "/" "\\" dir))
            old (getenv "PrinterStyleSheetDir")
            old (if old (vl-string-right-trim ";" old) ""))
      ;; Ban cu da THAY thu muc .ctb cua nguoi dung bang chinh thu muc nay: tra lai thu muc cha neu thu muc cha co .ctb
      (if (and (/= old "")
               (= (strcase (vl-string-right-trim "\\" old)) (strcase dn))
               (vl-directory-files (vl-filename-directory dn) "*.ctb" 1))
        (setq old (vl-filename-directory dn)))
      (if (not (vl-string-search (strcase dn) (strcase old)))
        (setq old (if (= old "") dn (strcat old ";" dn))))
      (setenv "PrinterStyleSheetDir" old)
    )
  )
)

;; 4. Ham tim thu muc 00-Core khong phu thuoc user/may co dinh
(defun PKTTC:detect-core-dir ( / candidates p base d res )
  (setq res nil)
  ;; Uu tien tim 000_PKTTC_Runtime.lsp vi ten nay duy nhat trong 00-Core
  (cond
    ((setq p (findfile "000_PKTTC_Runtime.lsp"))
      (setq res (vl-filename-directory p))
    )
    ((setq p (findfile "00-Core\\AutoLoadPKTTC_QLDA.lsp"))
      (setq res (vl-filename-directory p))
    )
    ((and (setq p (findfile "AutoLoadPKTTC_QLDA.lsp"))
          (= (strcase (vl-filename-base (vl-filename-directory p))) "00-CORE"))
      (setq res (vl-filename-directory p))
    )
    ((and (setq p (findfile "AutoLoadPKTTC_QLDA.lsp"))
          (vl-file-directory-p (strcat (vl-filename-directory p) "\\00-Core")))
      (setq res (strcat (vl-filename-directory p) "\\00-Core"))
    )
    ((and (getenv "PKTTC_CAD_HOME")
          (vl-file-directory-p (strcat (getenv "PKTTC_CAD_HOME") "\\02-Tools\\01-AutoLISP\\00-Core")))
      (setq res (strcat (getenv "PKTTC_CAD_HOME") "\\02-Tools\\01-AutoLISP\\00-Core"))
    )
  )
  res
)

;; ======================================================================================================================
(defun c:AutoLoadPKTTC_QLDA ( / oldCmd pth qlda_root dir_core dir_spec dir_util dir_cad dir_blk dir_fnt blk_subdirs lst core_rt core_007 x count_ok )
  (setq *PKTTC_QLDA_LOADED* T)
  (setq oldCmd (getvar "CMDECHO"))
  (setvar "CMDECHO" 0)
  (princ "\n[PKTTC-QLDA] Dang khoi dong bo AutoLISP 3 Tang Chuan Phong KT-TC Phuong Thanh...")

  (setq pth (PKTTC:detect-core-dir))
  (if (not pth)
    (progn
      (setvar "CMDECHO" oldCmd)
      (princ "\n[PKTTC-QLDA] LOI: Khong xac dinh duoc thu muc 00-Core. Hay them 02-Tools\\01-AutoLISP\\00-Core vao Support Path.")
      (princ)
    )
    (progn
      ;; Tu 00-Core lui 3 cap -> QLDA root (hoac bundle Shared)
      (setq qlda_root (PKTTC:parent-dir pth 3))
      (setq dir_core pth)
      (setq dir_spec (strcat (PKTTC:parent-dir pth 1) "\\01-ChuyenNganh"))
      (setq dir_util (strcat (PKTTC:parent-dir pth 1) "\\02-TienIch"))
      (setq dir_cad  (strcat qlda_root "\\03-MauBieu\\01-CAD\\PT-CAD-v1"))
      (if (not (vl-file-directory-p dir_cad))
        (setq dir_cad (strcat qlda_root "\\03-MauBieu\\01-CAD"))
      )
      (setq dir_blk  (strcat qlda_root "\\05-ThuVien\\01-Block-CAD"))
      (setq dir_fnt  (strcat qlda_root "\\05-ThuVien\\04-Fonts-SHX"))

      ;; Dang ky cac thu muc chinh vao Support File Search Path
      (PKTTC:sync-sfsp (list (PKTTC:parent-dir pth 1) dir_core dir_spec dir_util dir_cad dir_blk dir_fnt))

      ;; Dang ky de quy toan bo thu muc con cua Block CAD vao Support File Search Path
      (if (vl-file-directory-p dir_blk)
        (progn
          (setq blk_subdirs (PKTTC:get-subdirs-rec dir_blk))
          (PKTTC:sync-sfsp blk_subdirs)
        )
      )

      ;; Dang ky thu muc bang net in (.ctb): CHI THEM vao danh sach san co, KHONG thay the.
      ;; (Ban 2.1 truoc thay ca danh sach bang thu muc PT-CAD-v1 nen mat bang net KTTC/acad.ctb cua nguoi dung, INN bao loi.)
      (PKTTC:add-ctb-dir dir_cad)
      (PKTTC:add-ctb-dir (strcat (PKTTC:parent-dir pth 2) "\\Templates"))

      ;; === TANG 1: 00-CORE (NAP TU DONG 100% KHI MO BAN VE) ===
      (setq lst (vl-directory-files dir_core "*.lsp" 1))
      (setq lst (vl-remove "AutoLoadPKTTC_QLDA.lsp" lst))
      (setq lst (vl-remove "AutoLoadAllLisps.lsp" lst))
      (setq lst (vl-remove "acaddoc.lsp" lst))
      (setq lst (vl-remove "PKTTC_LISP_TEMPLATE.lsp" lst))

      ;; Sap xep: 000_PKTTC_Runtime.lsp DAU TIEN, 007...lsp SAU CUNG
      (setq core_rt "000_PKTTC_Runtime.lsp")
      (if (member core_rt lst)
        (setq lst (cons core_rt (vl-remove core_rt lst)))
      )
      (setq core_007 "007_E1,E2,TTT,TT,SCS,BOU,ED,HH,SL,WD,SXT,UP,CB,CQ.lsp")
      (if (member core_007 lst)
        (setq lst (append (vl-remove core_007 lst) (list core_007)))
      )

      ;; Nap them file binary (.vlx/.fas) trong 00-Core neu co (sau Runtime)
      (setq lst (append lst (vl-directory-files dir_core "*.vlx" 1) (vl-directory-files dir_core "*.fas" 1)))

      (setq count_ok 0)
      (foreach x lst
        (if (not (vl-catch-all-error-p (vl-catch-all-apply 'load (list (strcat dir_core "\\" x)))))
          (setq count_ok (1+ count_ok))
          (princ (strcat "\n[PKTTC-QLDA] Canh bao: Khong the nap tep Core " x))
        )
      )
      (princ (strcat "\n[PKTTC-QLDA] Da nap thanh cong " (itoa count_ok) " tep Core nen tang (Co Runtime bat loi)."))

      ;; === TANG 2: 01-CHUYEN NGANH (DEMAND-LOADING - NAP DONG KHI GO LENH) ===
      (autoload "Arrow.lsp" '("AR1" "AR2" "AR3" "AR4" "AR5" "AR6" "AR7" "ARROW_ON_POLYLINE" "AARCSETTINGS"))
      (autoload "DLA dim lien tiep tren duong cong.lsp" '("DLA"))
      (autoload "HC - Ve hinh chieu thep hinh STS.lsp" '("HC"))
      (autoload "TL-Total Length, TLT.lsp" '("TL" "TLT"))
      (autoload "Tinh dien tich Duong Nhat Duy CADVIET.lsp" '("HELP_DT" "DT1" "DT2" "DT3" "DT4" "T1"))
      (autoload "Trich chi tiet (TCT).lsp" '("TCT"))
      (autoload "[THE,THZ] Pick toa do va cao do by lisp.vn.LSP" '("THE" "THZ"))
      (autoload "bd, bda.lsp" '("BD" "BDA"))
      (autoload "ctd.lsp" '("CTD"))
      (autoload "nscd.lsp" '("NSCD"))
      (autoload "rdt_rai_doi_tuong.lsp" '("RDT"))
      (autoload "tcd_tinh_cao_do_trac_ngang.lsp" '("HELP_TCD" "TCD" "TCS" "CNCD"))
      (autoload "td(ghi toa do tren ban cad).lsp" '("TD"))
      (autoload "tdt.lsp" '("TDT" "TDTDEC" "TONGDIENTICH"))
      (autoload "text_to_excel.lsp" '("TEXTOEXCEL"))
      (autoload "ve0_ve truc toa do.lsp" '("VE0"))
      (autoload "vtn.lsp" '("VTN"))
      (autoload "vtx (them bot dinh Pline).lsp" '("VTX" "VTX1"))
      (autoload "xt_xuat_cao_do_ra_txt.lsp" '("XT"))

      ;; Stubs cho binary FAS/VLX Chuyen Nganh
      (defun c:DTA ( / ) (load "DTA (v2).VLX") (c:DTA))
      (defun c:CAC ( / ) (load "CAC-Calculator.export.result.fas") (c:CAC))
      (defun c:AVT ( / ) (load "avt-chia duong polyline theo cac duong giao cat.VLX") (c:AVT))

      ;; === TANG 3: 02-TIEN ICH (DEMAND-LOADING - NAP DONG KHI GO LENH) ===
      (autoload "3ut.lsp" '("3UT"))
      (autoload "AddObjectsToBlockV1-2.lsp" '("ADDTOBLOCK"))
      (autoload "BFindV2-0.lsp" '("BFIND"))
      (autoload "BatchAttributeEditorV1-5.lsp" '("BATTE"))
      (autoload "Block Quick (Lenh B - BB - QB).lsp" '("B" "BB" "QB"))
      (autoload "BurstUpgradedV1-7.lsp" '("PBURST" "NBURST"))
      (autoload "CHANGETEXTSTYLE.lsp" '("CHANGETEXTSTYLE"))
      (autoload "ChainSelV1-1.lsp" '("CSE"))
      (autoload "ChangeBlockBasePointV1-5.lsp" '("CBP" "CBPR"))
      (autoload "CopyRenameBlockV1-5.lsp" '("CRB" "RB"))
      (autoload "Danh STT, them bot noi dung Text, Att, Dim v1.04.lsp" '("HELP_STT2" "STT2" "FT" "C1" "C2" "1C"))
      (autoload "DoubleOffsetV1-12.lsp" '("DOF" "DOUBLEOFFSET"))
      (autoload "FindTextStr (tim text theo noi dung).lsp" '("FINDTEXTSTR"))
      (autoload "INP - In Preview de copy hinh sang Excel.lsp" '("INP"))
      (autoload "IncArrayV1-9.lsp" '("INCARRAY" "INCARRAYD"))
      (autoload "JustifyBasePointV1-1.lsp" '("JBP"))
      (autoload "ObjectBreakV1-0.lsp" '("BRK" "BRKO"))
      (autoload "OutlineObjectsV1-1.lsp" '("OUTLINE"))
      (autoload "PKTTC_BatchPurge.lsp" '("BPURGE" "PURGEALL" "PURGEDGN"))
      (autoload "QF1.lsp" '("QF1"))
      (autoload "QuickFilter-QF (with True Color).lsp" '("QF"))
      (autoload "ROT-Rotate nhieu doi tuong.lsp" '("ROT"))
      (autoload "RTL.lsp" '("RTL"))
      (autoload "SS.lsp" '("SS"))
      (autoload "SSE.lsp" '("SSE"))
      (autoload "STT.lsp" '("STT"))
      (autoload "SXD.lsp" '("SXD"))
      (autoload "StealV1-8.lsp" '("STEAL" "STEALALL" "STEALLAST" "STEALTEMPLATE" "STEALTEMPLATES"))
      (autoload "TextCalcV1-0.lsp" '("TC" "TEXTCALC"))
      (autoload "VPOutlineV1-3.lsp" '("VPO" "VPOL" "VPOA"))
      (autoload "bl1 (chuyen toan bo Object trong ban ve ve Layer hien hanh giu nguyen mau).lsp" '("BL1"))
      (autoload "c2p_convert_to_plines.lsp" '("C2P"))
      (autoload "cf%.lsp" '("CF%"))
      (autoload "dtb-doi ten block.lsp" '("DTB"))
      (autoload "fakedims.lsp" '("FAKEDIMS"))
      (autoload "inn.lsp" '("INN" "XOATENMAYINREG"))
      (autoload "mtr.lsp" '("MTR"))
      (autoload "ob2wo (OBject to WipeOut).lsp" '("OB2WO"))
      (autoload "qff.lsp" '("SO"))
      (autoload "sci - scale nhieu block tai diem chen cua tung blok.lsp" '("SCI"))
      (autoload "t2u TEXT MTEXT.lsp" '("T2U"))
      (autoload "t2u_4.LSP" '("T2U2"))
      (autoload "uabc.lsp" '("UABC"))
      (autoload "VnFontConvert_PKTTC.lsp" '("VFC" "VFCA" "C2U" "AJSFIXFONT" "FIXFONT"))

      ;; Stubs cho binary FAS/VLX Tien Ich
      (defun c:MPL ( / ) (load "MPL 1-12.VLX") (c:MPL))
      (defun c:CF  ( / ) (load "chuyen font c_cf - free.fas") (c:CF))
      (defun c:CONVERTFONT ( / ) (load "convertfont.VLX") (c:CONVERTFONT))
      (defun c:VLX ( / ) (load "vlx.VLX") (c:VLX))

      ;; Aliases mo rong an toan
      (defun c:BURST ( / )
        (if (not c:pburst)
          (if (findfile "BurstUpgradedV1-7.lsp")
            (load "BurstUpgradedV1-7.lsp")
            (princ "\n[PKTTC] Khong tim thay BurstUpgradedV1-7.lsp trong Support Path.")
          )
        )
        (if c:pburst (c:pburst))
        (princ)
      )
      (defun c:BURSTU ( / ) (c:BURST))
      (defun c:DOFF ( / )
        (if (not c:DOf)
          (if (findfile "DoubleOffsetV1-12.lsp")
            (load "DoubleOffsetV1-12.lsp")
            (princ "\n[PKTTC] Khong tim thay DoubleOffsetV1-12.lsp trong Support Path.")
          )
        )
        (if c:DOf (c:DOf))
        (princ)
      )

      (setvar "CMDECHO" oldCmd)
      (princ "\n[PKTTC-QLDA] Da san sang 63 tien ich Chuyen Nganh & Tien Ich (v2.1 PT-CAD STANDARD).")
      (princ)
    )
  )
)

;; Alias giu tuong thich nguoc
(defun c:AutoLoadAllLisps ( / )
  (c:AutoLoadPKTTC_QLDA)
)

;; Tu dong nap khi mo ban ve (chi chay 1 lan tren moi ban ve, KHONG chen TMPT.DWG cu)
(if (not (boundp '*PKTTC_DOC_INIT_DONE*))
  (progn
    (setq *PKTTC_DOC_INIT_DONE* T)
    (c:AutoLoadPKTTC_QLDA)
  )
)
(princ)
