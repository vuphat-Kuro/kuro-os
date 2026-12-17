;; ======================================================================================================================
;; 000_PKTTC_Runtime.lsp - Hat nhan Runtime, Bao toan Trang thai, Bat loi Toan dien & Khoi tao Chuan PT-CAD
;; Tac gia   : Phong Ky thuat - Thi cong (PKTTC) - Cong ty CP DTXD Giao thong Phuong Thanh
;; Phien ban : v1.0 (2026-12-01)
;; Tieu chuan: PT-CAD STANDARD (76 Master Layers, 5 TextStyles, DimStyles D/DA3/DM, PSLTSCALE=1/MSLTSCALE=1/LTSCALE=1)
;; Chuc nang :
;;   1. Ngan xep trang thai tai nhap (*PKTTC_CTX_STACK*): pk:begin / pk:end / pk:error
;;      - Luu va hoan tra an toan CMDECHO, OSMODE, CLAYER, TEXTSTYLE, ORTHOMODE, DIMZIN, ATTDIA, ATTREQ, ...
;;      - Dong UndoMark, dong File handle / DCL tam, huy lenh dang mo do & khoi phuc UCS neu co thay doi.
;;      - Cau noi tuong thich nguoc: start-progn / done-progn / error-progn.
;;   2. Anh xa Layer chuan PT-CAD (pk:layer-for / pk:ensure-layer) & Kiem tra nil an toan.
;;   3. Khoi tao va dong bo 5 TextStyle + DimStyle (D<scale>, DA3-<scale>, DM<scale>) + 76 Master Layers (pk:init-pt-cad).
;; ======================================================================================================================

(vl-load-com)

;; --- BIEN TOAN CUC NGAN XEP NGU CANH ---
(if (not (boundp '*PKTTC_CTX_STACK*)) (setq *PKTTC_CTX_STACK* nil))
(if (not (boundp '*PKTTC_LISP_ROOT*)) (setq *PKTTC_LISP_ROOT* nil))

(setq *PKTTC_DEFAULT_VARS*
  '("CMDECHO" "OSMODE" "ORTHOMODE" "DIMZIN" "CECOLOR" "CELTYPE" "CELWEIGHT"
    "ATTDIA" "ATTREQ" "REGENMODE" "QAFLAGS" "PICKBOX" "PLINEWID")
)

;; ======================================================================================================================
;; PHAN 1: TIEN ICH CO BAN & TIM DUONG DAN DONG
;; ======================================================================================================================

(defun pk:ptcad-root ( / f dir )
  (cond
    ((and *PKTTC_LISP_ROOT* (vl-file-directory-p *PKTTC_LISP_ROOT*))
      *PKTTC_LISP_ROOT*
    )
    ((setq f (findfile "000_PKTTC_Runtime.lsp"))
      (setq dir (vl-filename-directory f))
      (if (= (strcase (vl-filename-base dir)) "00-CORE")
        (setq *PKTTC_LISP_ROOT* (vl-filename-directory dir))
        (setq *PKTTC_LISP_ROOT* dir)
      )
      *PKTTC_LISP_ROOT*
    )
    ((setq f (findfile "AutoLoadPKTTC_QLDA.lsp"))
      (setq dir (vl-filename-directory f))
      (if (= (strcase (vl-filename-base dir)) "00-CORE")
        (setq *PKTTC_LISP_ROOT* (vl-filename-directory dir))
        (setq *PKTTC_LISP_ROOT* dir)
      )
      *PKTTC_LISP_ROOT*
    )
    (T nil)
  )
)

(defun pk:has-acad-com ( / res )
  (setq res (vl-catch-all-apply 'vlax-get-acad-object nil))
  (if (or (vl-catch-all-error-p res) (null res)) nil res)
)

(defun pk:get-actdoc ( / app res )
  (if (setq app (pk:has-acad-com))
    (progn
      (setq res (vl-catch-all-apply 'vla-get-ActiveDocument (list app)))
      (if (vl-catch-all-error-p res) nil res)
    )
    nil
  )
)

(defun pk:cmd-sync ( args / )
  (if (and (boundp 'command-s) (or (= (type command-s) 'SUBR) (= (type command-s) 'EXRXSUBR)))
    (vl-catch-all-apply 'command-s args)
    (vl-catch-all-apply 'vl-cmdf args)
  )
)

(defun pk:start-undo ( / doc oldCmd )
  (if (setq doc (pk:get-actdoc))
    (vl-catch-all-apply 'vla-StartUndoMark (list doc))
    (progn
      (setq oldCmd (pk:safe-getvar "CMDECHO"))
      (pk:safe-setvar "CMDECHO" 0)
      (vl-catch-all-apply 'vl-cmdf (list "_.UNDO" "_Begin"))
      (pk:safe-setvar "CMDECHO" oldCmd)
    )
  )
  T
)

(defun pk:end-undo ( / doc oldCmd )
  (if (setq doc (pk:get-actdoc))
    (vl-catch-all-apply 'vla-EndUndoMark (list doc))
    (if (= (logand (getvar "CMDACTIVE") 3) 0)
      (progn
        (setq oldCmd (pk:safe-getvar "CMDECHO"))
        (pk:safe-setvar "CMDECHO" 0)
        (pk:cmd-sync (list "_.UNDO" "_End"))
        (pk:safe-setvar "CMDECHO" oldCmd)
      )
    )
  )
  T
)

(defun pk:safe-getvar ( v / res )
  (setq res (vl-catch-all-apply 'getvar (list v)))
  (if (vl-catch-all-error-p res) nil res)
)

(defun pk:safe-setvar ( v val / u )
  (if (not (null val))
    (progn
      (setq u (strcase (if (= (type v) 'SYM) (vl-symbol-name v) v)))
      (cond
        ((= u "CLAYER")
          (if (and (= (type val) 'STR)
                   (tblsearch "LAYER" val)
                   (zerop (logand 1 (cdr (assoc 70 (tblsearch "LAYER" val))))))
            (vl-catch-all-apply 'setvar (list "CLAYER" val))
          )
        )
        ((= u "TEXTSTYLE")
          (if (and (= (type val) 'STR) (tblsearch "STYLE" val))
            (vl-catch-all-apply 'setvar (list "TEXTSTYLE" val))
          )
        )
        ((= u "CTAB")
          (if (and (= (type val) 'STR) (/= val ""))
            (vl-catch-all-apply 'setvar (list "CTAB" val))
          )
        )
        (T
          (vl-catch-all-apply 'setvar (list u val))
        )
      )
    )
  )
)

(defun pk:sendkeys ( keys / wsh )
  (if (pk:has-acad-com)
    (progn
      (setq wsh (vl-catch-all-apply 'vlax-create-object (list "WScript.Shell")))
      (if (and wsh (not (vl-catch-all-error-p wsh)))
        (progn
          (vl-catch-all-apply 'vlax-invoke-method (list wsh 'SendKeys keys))
          (vl-catch-all-apply 'vlax-release-object (list wsh))
        )
      )
    )
  )
  (princ)
)

(defun pk:str-split ( str sep / pos lst )
  (while (setq pos (vl-string-search sep str))
    (setq lst (cons (substr str 1 pos) lst)
          str (substr str (+ pos 1 (strlen sep)))
    )
  )
  (reverse (cons str lst))
)

;; ======================================================================================================================
;; PHAN 2: HE THONG BAT LOI & BAO TOAN TRANG THAI TAI NHAP (*PKTTC_CTX_STACK*)
;; Frame structure (8 elements):
;;   0: cmdName   (str)
;;   1: savedVars (alist of (VARNAME . val))
;;   2: keptVars  (list of VARNAME strings)
;;   3: useUndo   (T/nil)
;;   4: ucsChg    (T/nil)
;;   5: files     (list of file descriptors)
;;   6: dcls      (list of (dch . dclPath))
;;   7: prevErr   (previous *error* handler)
;; ======================================================================================================================

(defun pk:unique-varnames ( lst / out u )
  (foreach item lst
    (setq u (strcase (if (= (type item) 'SYM) (vl-symbol-name item) (if (= (type item) 'STR) item ""))))
    (if (and (/= u "") (not (member u out)))
      (setq out (append out (list u)))
    )
  )
  out
)

(defun pk:update-top-frame ( idx newVal / top n lst i )
  (if *PKTTC_CTX_STACK*
    (progn
      (setq top (car *PKTTC_CTX_STACK*)
            lst nil
            i 0
            n (length top))
      (while (< i n)
        (setq lst (append lst (list (if (= i idx) newVal (nth i top))))
              i (1+ i))
      )
      (setq *PKTTC_CTX_STACK* (cons lst (cdr *PKTTC_CTX_STACK*)))
    )
  )
)

(defun pk:begin ( cmdName varList useUndo useUcs / allVars saved v val frame )
  (setq allVars (pk:unique-varnames (append *PKTTC_DEFAULT_VARS* varList)))
  (setq saved nil)
  (foreach v allVars
    (setq val (pk:safe-getvar v))
    (if (not (null val))
      (setq saved (cons (cons v val) saved))
    )
  )
  (setq saved (reverse saved))
  ;; Chi khung ngoai cung mo nhom Undo: lenh goi long nhau (SL goi CHL, CTL...) van hoan tac bang 1 lan U
  (if (and useUndo (vl-some '(lambda ( f ) (nth 3 f)) *PKTTC_CTX_STACK*)) (setq useUndo nil))
  (setq frame (list (if cmdName cmdName "PKTTC") saved nil useUndo nil nil nil *error*))
  (setq *PKTTC_CTX_STACK* (cons frame *PKTTC_CTX_STACK*))
  (setq *error* pk:error)
  (if useUndo (pk:start-undo))
  (if useUcs (pk:ucs-world))
  T
)

(defun pk:keep-var ( varName / top kept u )
  (if *PKTTC_CTX_STACK*
    (progn
      (setq top (car *PKTTC_CTX_STACK*)
            u (strcase (if (= (type varName) 'SYM) (vl-symbol-name varName) varName))
            kept (nth 2 top))
      (if (not (member u kept))
        (pk:update-top-frame 2 (cons u kept))
      )
    )
  )
)

(defun pk:register-file ( fh / top files )
  (if (and *PKTTC_CTX_STACK* fh)
    (progn
      (setq top (car *PKTTC_CTX_STACK*)
            files (nth 5 top))
      (pk:update-top-frame 5 (cons fh files))
    )
  )
  fh
)

(defun pk:register-dcl ( dch dclPath / top dcls )
  (if *PKTTC_CTX_STACK*
    (progn
      (setq top (car *PKTTC_CTX_STACK*)
            dcls (nth 6 top))
      (pk:update-top-frame 6 (cons (cons dch dclPath) dcls))
    )
  )
)

(defun pk:ucs-world ( / oldCmd )
  (if *PKTTC_CTX_STACK*
    (progn
      (setq oldCmd (pk:safe-getvar "CMDECHO"))
      (pk:safe-setvar "CMDECHO" 0)
      (vl-catch-all-apply 'vl-cmdf (list "_.UCS" "_W"))
      (pk:safe-setvar "CMDECHO" oldCmd)
      (pk:update-top-frame 4 T)
    )
  )
)

(defun pk:restore-frame ( frame isError / cmdName saved kept useUndo ucsChg files dcls prevErr pair fh d oldCmd )
  (setq cmdName (nth 0 frame)
        saved   (nth 1 frame)
        kept    (nth 2 frame)
        useUndo (nth 3 frame)
        ucsChg  (nth 4 frame)
        files   (nth 5 frame)
        dcls    (nth 6 frame)
        prevErr (nth 7 frame))

  ;; 1. Dong file handle & DCL tam neu con mo
  (foreach fh files
    (if (= (type fh) 'FILE)
      (vl-catch-all-apply 'close (list fh))
    )
  )
  (foreach d dcls
    (if (and (car d) (= (type (car d)) 'INT) (> (car d) 0))
      (vl-catch-all-apply 'unload_dialog (list (car d)))
    )
    (if (and (cdr d) (= (type (cdr d)) 'STR) (findfile (cdr d)))
      (vl-catch-all-apply 'vl-file-delete (list (cdr d)))
    )
  )

  ;; 2. Khoi phuc bien he thong (bo qua keptVars neu ket thuc binh thuong)
  (foreach pair saved
    (if (or isError (not (member (car pair) kept)))
      (pk:safe-setvar (car pair) (cdr pair))
    )
  )

  ;; 3. Tra *error* ve trang thai truoc do
  (setq *error* prevErr)

  ;; 4. Thu huy lenh AutoCAD dang mo do neu thoat bang Esc/Loi bang command-s an toan
  (if (and isError
           (> (logand (getvar "CMDACTIVE") 3) 0)
           (boundp 'command-s)
           (or (= (type command-s) 'SUBR) (= (type command-s) 'EXRXSUBR)))
    (progn
      (setq oldCmd 0)
      (while (and (> (logand (getvar "CMDACTIVE") 3) 0) (< oldCmd 4))
        (setq oldCmd (1+ oldCmd))
        (vl-catch-all-apply 'command-s nil)
      )
    )
  )

  ;; 5. Khoi phuc UCS & dong Undo group khi khong con lenh mo do
  (if (= (logand (getvar "CMDACTIVE") 3) 0)
    (progn
      (if ucsChg
        (progn
          (setq oldCmd (pk:safe-getvar "CMDECHO"))
          (pk:safe-setvar "CMDECHO" 0)
          (pk:cmd-sync (list "_.UCS" "_P"))
          (pk:safe-setvar "CMDECHO" oldCmd)
        )
      )
      (if useUndo (pk:end-undo))
    )
  )
  (redraw)
  T
)

(defun pk:end ( / frame )
  (if *PKTTC_CTX_STACK*
    (progn
      (setq frame (car *PKTTC_CTX_STACK*)
            *PKTTC_CTX_STACK* (cdr *PKTTC_CTX_STACK*))
      (pk:restore-frame frame nil)
    )
  )
  (princ)
)

(defun pk:error ( msg / frame lastCmd isCancel )
  (setq lastCmd "PKTTC")
  (while *PKTTC_CTX_STACK*
    (setq frame (car *PKTTC_CTX_STACK*)
          lastCmd (nth 0 frame)
          *PKTTC_CTX_STACK* (cdr *PKTTC_CTX_STACK*))
    (pk:restore-frame frame T)
  )
  (setq isCancel
    (and msg
         (wcmatch (strcase msg t) "*break*,*cancel*,*exit*,*quit*,*function cancelled*"))
  )
  (if (and msg (/= msg "") (not isCancel))
    (princ (strcat "\n[PKTTC-ERR] " lastCmd ": " msg))
    (if isCancel
      (princ (strcat "\n[PKTTC] Da huy lenh " lastCmd " va hoan tra trang thai an toan."))
    )
  )
  (princ)
)

;; --- CAU NOI TUONG THICH NGUOC CHO CAC LISP CU ---
(defun start-progn ( )
  (pk:begin "LEGACY-PROGN" '("CLAYER" "TEXTSTYLE" "DYNPROMPT" "DYNMODE") T nil)
)

(defun done-progn ( )
  (pk:end)
)

(defun error-progn ( msg )
  (pk:error msg)
)

;; ======================================================================================================================
;; PHAN 3: KHOI TAO & DONG BO CHUAN PT-CAD STANDARD (76 MASTER LAYERS, 5 TEXTSTYLES, DIMSTYLES)
;; ======================================================================================================================

;; Bang 76 Master Layers chuan hoa tu 06-QuyTac/PT-CAD-Standard/pkttc_standard.json
;; Cau truc: (Name ACI Linetype Lineweight*100 PlotFlag Scope)
(setq *PKTTC_MASTER_LAYERS*
  '(
    ;; GENERAL (15)
    ("GN-BORDER"       7   "Continuous"  50 1 "GENERAL")
    ("GN-TITLE"        2   "Continuous"  25 1 "GENERAL")
    ("GN-GRID"         251 "CENTER"      13 1 "GENERAL")
    ("GN-AXIS-CL"      9   "CENTER"      18 1 "GENERAL")
    ("GN-DETAIL"       2   "Continuous"  25 1 "GENERAL")
    ("GN-BREAK"        8   "Continuous"  18 1 "GENERAL")
    ("GN-VPORT-NP"     230 "Continuous"  13 0 "GENERAL")
    ("GN-DEFPOINTS"    7   "Continuous"  13 0 "GENERAL")
    ("AN-TEXT"         3   "Continuous"  25 1 "GENERAL")
    ("AN-TITLE-TXT"    3   "Continuous"  35 1 "GENERAL")
    ("AN-DIM"          8   "Continuous"  18 1 "GENERAL")
    ("AN-HATCH"        252 "Continuous"  13 1 "GENERAL")
    ("AN-SYMB"         4   "Continuous"  25 1 "GENERAL")
    ("AN-REV-CLD"      1   "Continuous"  35 1 "GENERAL")
    ("XR-BASE-NP"      251 "Continuous"  13 1 "GENERAL")
    ;; ROAD (19)
    ("SV-TOPO-EX"      32  "DASHED"      13 1 "ROAD")
    ("SV-CONTOUR-EX"   34  "Continuous"  13 1 "ROAD")
    ("SV-BOREHOLE"     30  "Continuous"  25 1 "ROAD")
    ("SV-UTIL-EX"      40  "HIDDEN"      18 1 "ROAD")
    ("SV-ROW"          14  "PHANTOM"     35 1 "ROAD")
    ("RD-ALIGN-CL"     1   "CENTER"      35 1 "ROAD")
    ("RD-STATION"      3   "Continuous"  25 1 "ROAD")
    ("RD-PAVE"         7   "Continuous"  35 1 "ROAD")
    ("RD-PAVE-CUT"     7   "Continuous"  50 1 "ROAD")
    ("RD-SHOULDER"     2   "Continuous"  25 1 "ROAD")
    ("RD-MEDIAN"       5   "Continuous"  25 1 "ROAD")
    ("RD-SLOPE"        2   "Continuous"  18 1 "ROAD")
    ("RD-EMBANK-EX"    252 "DASHED"      13 1 "ROAD")
    ("RD-PROF-GRID"    251 "Continuous"  13 1 "ROAD")
    ("RD-SIGN"         70  "Continuous"  25 1 "ROAD")
    ("RD-LIGHT"        82  "Continuous"  25 1 "ROAD")
    ("DR-CULV"         140 "Continuous"  35 1 "ROAD")
    ("DR-DITCH"        150 "Continuous"  25 1 "ROAD")
    ("DR-PIPE-HID"     142 "HIDDEN"      25 1 "ROAD")
    ;; BRIDGE (22)
    ("BR-ALIGN-CL"     1   "CENTER"      35 1 "BRIDGE")
    ("BR-PILE"         4   "Continuous"  25 1 "BRIDGE")
    ("BR-PILE-HID"     4   "HIDDEN"      25 1 "BRIDGE")
    ("BR-FOOTING"      7   "Continuous"  35 1 "BRIDGE")
    ("BR-PIER"         7   "Continuous"  35 1 "BRIDGE")
    ("BR-ABUT"         7   "Continuous"  35 1 "BRIDGE")
    ("BR-GIRDER"       7   "Continuous"  35 1 "BRIDGE")
    ("BR-DECK"         7   "Continuous"  35 1 "BRIDGE")
    ("BR-CONC-CUT"     7   "Continuous"  50 1 "BRIDGE")
    ("BR-CONC-HID"     4   "HIDDEN"      25 1 "BRIDGE")
    ("BR-REBAR-MAIN"   1   "Continuous"  35 1 "BRIDGE")
    ("BR-REBAR-STIR"   6   "Continuous"  25 1 "BRIDGE")
    ("BR-REBAR-SEC"    2   "Continuous"  18 1 "BRIDGE")
    ("BR-TENDON"       210 "PHANTOM"     35 1 "BRIDGE")
    ("BR-ANCHOR"       200 "Continuous"  25 1 "BRIDGE")
    ("BR-STEEL"        170 "Continuous"  35 1 "BRIDGE")
    ("BR-STEEL-CUT"    170 "Continuous"  50 1 "BRIDGE")
    ("BR-STEEL-CONN"   172 "Continuous"  25 1 "BRIDGE")
    ("BR-BEARING"      5   "Continuous"  25 1 "BRIDGE")
    ("BR-EXPJOINT"     5   "Continuous"  25 1 "BRIDGE")
    ("BR-RAIL"         2   "Continuous"  25 1 "BRIDGE")
    ("BR-WATER"        130 "PHANTOM"     18 1 "BRIDGE")
    ;; TEMP (20)
    ("TP-MAIN-CUT"     7   "Continuous"  50 1 "TEMP")
    ("TP-MAIN"         1   "Continuous"  35 1 "TEMP")
    ("TP-SEC"          2   "Continuous"  25 1 "TEMP")
    ("TP-CONN"         6   "Continuous"  18 1 "TEMP")
    ("TP-HID"          4   "HIDDEN"      25 1 "TEMP")
    ("TP-PERM-REF"     253 "Continuous"  13 1 "TEMP")
    ("TP-FORM"         30  "Continuous"  25 1 "TEMP")
    ("TP-SHORE"        1   "Continuous"  35 1 "TEMP")
    ("TP-SPIL"         11  "Continuous"  35 1 "TEMP")
    ("TP-STRUT"        1   "Continuous"  35 1 "TEMP")
    ("TP-ANCHOR"       210 "DASHED"      25 1 "TEMP")
    ("TP-TRUSS"        170 "Continuous"  35 1 "TEMP")
    ("TP-JETTY"        42  "Continuous"  35 1 "TEMP")
    ("TP-EQUIP"        90  "Continuous"  25 1 "TEMP")
    ("TP-CRANE-RAD"    10  "DASHED"      18 1 "TEMP")
    ("TP-SITE-ROAD"    52  "Continuous"  25 1 "TEMP")
    ("TP-YARD"         62  "DASHED"      18 1 "TEMP")
    ("TP-SAFETY"       1   "Continuous"  25 1 "TEMP")
    ("TP-MONITOR"      220 "Continuous"  25 1 "TEMP")
    ("TP-PHASE-DM"     252 "DASHED"      18 1 "TEMP")
  )
)

(defun pk:load-linetype ( ltp / oldCmd f ok )
  (cond
    ((or (null ltp) (= (strcase ltp) "CONTINUOUS")) "Continuous")
    ((tblsearch "LTYPE" ltp) ltp)
    (T
      (setq oldCmd (pk:safe-getvar "CMDECHO"))
      (pk:safe-setvar "CMDECHO" 0)
      (foreach fn '("PT-LINETYPES.lin" "acadiso.lin" "acad.lin")
        (if (and (not (tblsearch "LTYPE" ltp)) (setq f (findfile fn)))
          (vl-catch-all-apply 'vl-cmdf (list "_.LINETYPE" "_L" ltp f ""))
        )
      )
      (pk:safe-setvar "CMDECHO" oldCmd)
      (if (tblsearch "LTYPE" ltp) ltp "Continuous")
    )
  )
)

(defun pk:ensure-layer ( name aci ltype lw100 plotFlag / lt ent def )
  (setq lt (pk:load-linetype ltype))
  (setq def
    (list
      '(0 . "LAYER")
      '(100 . "AcDbSymbolTableRecord")
      '(100 . "AcDbLayerTableRecord")
      (cons 2 name)
      '(70 . 0)
      (cons 62 (if (and aci (> aci 0) (< aci 256)) aci 7))
      (cons 6 lt)
      (cons 290 (if (and plotFlag (/= plotFlag 0)) 1 0))
      (cons 370 (if lw100 lw100 -3))
    )
  )
  (if (setq ent (tblobjname "LAYER" name))
    (if (= (logand 1 (cdr (assoc 70 (entget ent)))) 1)
      name ; Giu nguyen neu dang bi Freeze
      name
    )
    (progn
      (vl-catch-all-apply 'entmake (list def))
      name
    )
  )
)

(defun pk:ensure-master-layer ( name / spec )
  (setq spec (assoc name *PKTTC_MASTER_LAYERS*))
  (if spec
    (pk:ensure-layer (nth 0 spec) (nth 1 spec) (nth 2 spec) (nth 3 spec) (nth 4 spec))
    name
  )
)

(defun pk:layer-for ( kind / k lay )
  (setq k (if (= (type kind) 'STR) (strcase kind) (if (= (type kind) 'SYM) (strcase (vl-symbol-name kind)) "")))
  (setq lay
    (cond
      ((or (= k "DIM") (= k "LEADER")) "AN-DIM")
      ((= k "TEXT")   "AN-TEXT")
      ((= k "TITLE")  "AN-TITLE-TXT")
      ((= k "HATCH")  "AN-HATCH")
      ((= k "SYMB")   "AN-SYMB")
      ((= k "BREAK")  "GN-BREAK")
      ((= k "AXIS")   "GN-AXIS-CL")
      ((= k "VPORT")  "GN-VPORT-NP")
      ((= k "BORDER") "GN-BORDER")
      ((= k "GRID")   "GN-GRID")
      ((= k "REV")    "AN-REV-CLD")
      ((= k "XREF")   "XR-BASE-NP")
      (T "GN-DETAIL")
    )
  )
  (pk:ensure-master-layer lay)
  lay
)

(defun pk:upsert-textstyle ( name fontFile wf ttfFamily boldFlag / ent edef )
  (regapp "ACAD")
  (setq edef
    (list
      '(0 . "STYLE")
      '(100 . "AcDbSymbolTableRecord")
      '(100 . "AcDbTextStyleTableRecord")
      (cons 2 name)
      '(70 . 0)
      '(40 . 0.0)
      (cons 41 wf)
      '(50 . 0.0)
      '(71 . 0)
      '(42 . 2.5)
      (cons 3 fontFile)
      '(4 . "")
    )
  )
  (if (and ttfFamily (/= ttfFamily ""))
    (setq edef
      (append edef
        (list
          (list -3
            (list "ACAD"
              (cons 1000 ttfFamily)
              (cons 1071 (if boldFlag 33554432 0))
            )
          )
        )
      )
    )
  )
  (if (setq ent (tblobjname "STYLE" name))
    (vl-catch-all-apply 'entmod (list (cons (cons -1 ent) (cdr edef))))
    (vl-catch-all-apply 'entmake (list edef))
  )
  name
)

;; Chuan cu dat ten style "Arial Unicode MS*" (font ARIALUNI.ttf, khong co chu dam): doi TEN sang "Arial*" (doi tuong dung style tu theo
;; vi tham chieu theo ma noi bo), roi dat font Arial that. Co san style ten moi thi khong doi ten, chi dat font cho ten moi.
(defun pk:rename-legacy-textstyle ( old new / oldU )
  (if (and (tblobjname "STYLE" old) (not (tblobjname "STYLE" new)))
    (vl-catch-all-apply 'vl-cmdf (list "_.-RENAME" "_S" old new))
  )
)

(defun pk:ensure-textstyles ( / )
  ;; 4 TextStyle Arial chot theo quy chuan PT-CAD STANDARD (doi sang Arial 01/12/2026: co chu dam that, khong can cai font)
  (pk:rename-legacy-textstyle "Arial Unicode MS-20" "Arial-20")
  (pk:rename-legacy-textstyle "Arial Unicode MS"    "Arial")
  (pk:rename-legacy-textstyle "Arial Unicode MS-35" "Arial-35")
  (pk:rename-legacy-textstyle "Arial Unicode MS-50" "Arial-50")
  ;; uv-abc (SHX) chi de san khi can; quy tac ve KHONG dung (Dim, chu, khung ten deu dung Arial)
  (pk:upsert-textstyle "uv-abc"   "uv-abc.shx"  0.75 nil nil)
  (pk:upsert-textstyle "Arial-20" "arial.ttf"   0.90 "Arial" nil)
  (pk:upsert-textstyle "Arial"    "arial.ttf"   0.90 "Arial" nil)
  (pk:upsert-textstyle "Arial-35" "arialbd.ttf" 0.90 "Arial" T)
  (pk:upsert-textstyle "Arial-50" "arialbd.ttf" 0.90 "Arial" T)
  T
)

(defun pk:ensure-dimstyle ( styleName scaleVal txtMm decVal / oldCmd isSmall asz exe gap )
  (setq oldCmd (pk:safe-getvar "CMDECHO"))
  (pk:safe-setvar "CMDECHO" 0)
  (pk:ensure-textstyles)
  (setq isSmall (<= txtMm 2.05)
        asz (if isSmall 1.25 1.5)
        exe (if isSmall 0.60 0.80)
        gap (if isSmall 0.50 0.60)
  )
  ;; Thiet lap thong so Dim chuan PT-CAD (Non-Annotative, DIMTXSTY=Arial (Arial-20 neu chu 2.0 mm), BYLAYER)
  (pk:safe-setvar "DIMTXSTY" (if isSmall "Arial-20" "Arial"))
  (pk:safe-setvar "DIMTXT"   txtMm)
  (pk:safe-setvar "DIMASZ"   asz)
  (pk:safe-setvar "DIMEXE"   exe)
  (pk:safe-setvar "DIMEXO"   0.8)
  (pk:safe-setvar "DIMGAP"   gap)
  (pk:safe-setvar "DIMCLRD"  256)
  (pk:safe-setvar "DIMCLRE"  256)
  (pk:safe-setvar "DIMCLRT"  3)
  (pk:safe-setvar "DIMDEC"   decVal)
  (pk:safe-setvar "DIMLFAC"  1.0)
  (pk:safe-setvar "DIMSCALE" (float scaleVal))
  (pk:safe-setvar "DIMTIH"   0)
  (pk:safe-setvar "DIMTOH"   0)
  (pk:safe-setvar "DIMTAD"   1)
  (pk:safe-setvar "DIMTMOVE" 2)
  (pk:safe-setvar "DIMZIN"   8)
  (pk:safe-setvar "DIMSE1"   0)
  (pk:safe-setvar "DIMSE2"   0)
  (pk:safe-setvar "DIMTOFL"  1)
  (if (tblsearch "DIMSTYLE" styleName)
    (vl-catch-all-apply 'vl-cmdf (list "_.-DIMSTYLE" "_S" styleName "_Y"))
    (vl-catch-all-apply 'vl-cmdf (list "_.-DIMSTYLE" "_S" styleName))
  )
  (pk:safe-setvar "CMDECHO" oldCmd)
  styleName
)

(defun pk:init-pt-cad ( scope unitMode / s u cntLay spec sc )
  (setq s (if scope (strcase scope) "ALL")
        u (if unitMode (strcase unitMode) "MM")
        cntLay 0)
  ;; 1. Khoi tao Layer theo scope (GENERAL luon duoc tao)
  (foreach spec *PKTTC_MASTER_LAYERS*
    (if (or (= s "ALL") (= (nth 5 spec) "GENERAL") (= (nth 5 spec) s))
      (progn
        (pk:ensure-layer (nth 0 spec) (nth 1 spec) (nth 2 spec) (nth 3 spec) (nth 4 spec))
        (setq cntLay (1+ cntLay))
      )
    )
  )
  ;; 2. Khoi tao 5 TextStyle chuan
  (pk:ensure-textstyles)
  ;; 3. Khoi tao he DimStyle chuan (D<scale>, DA3-<scale>, DM<scale>)
  (foreach sc '(1 10 20 25 30 50 100 150 200 250 500 1000)
    (pk:ensure-dimstyle (strcat "D" (itoa sc)) sc 2.5 0)
  )
  (foreach sc '(50 100)
    (pk:ensure-dimstyle (strcat "DA3-" (itoa sc)) sc 2.0 0)
  )
  (if (or (= u "M") (= s "ALL") (= s "ROAD"))
    (foreach sc '(50 100 200 500 1000 2000)
      (pk:ensure-dimstyle (strcat "DM" (itoa sc)) (/ (float sc) 1000.0) 2.5 2)
    )
  )
  ;; 4. Dat bien he thong chuan PT-CAD
  (pk:safe-setvar "PSLTSCALE"  1)
  (pk:safe-setvar "MSLTSCALE"  1)
  (pk:safe-setvar "LTSCALE"    1.0)
  (pk:safe-setvar "CELTSCALE"  1.0)
  (pk:safe-setvar "CECOLOR"    "BYLAYER")
  (pk:safe-setvar "CELTYPE"    "BYLAYER")
  (pk:safe-setvar "CELWEIGHT"  -1)
  (pk:safe-setvar "TEXTSTYLE"  "Arial")
  (pk:safe-setvar "INSUNITS"   (if (= u "M") 6 4))
  (pk:safe-setvar "CLAYER"     "AN-DIM")
  ;; Dat DimStyle hien hanh tuong ung don vi
  (if (= u "M")
    (vl-catch-all-apply 'vl-cmdf (list "_.-DIMSTYLE" "_R" "DM500"))
    (vl-catch-all-apply 'vl-cmdf (list "_.-DIMSTYLE" "_R" "D50"))
  )
  (pk:safe-setvar "CLAYER" "0")
  cntLay
)

;; ======================================================================================================================
;; pk:native - Chay lenh goc cua AutoCAD roi TRA quyen cho nguoi dung (khong dung vong lap `command pause`).
;; Lenh con dang cho nhap nen quet chon cua so/cat chon, giu osnap, kep truc... hoat dong dung nhu ban dau.
;; varPairs = ((BIEN . GIATRI) ...): doi tam truoc khi chay, tu khoi phuc khi lenh goc ket thuc hoac bi Esc.
;; ======================================================================================================================
(defun pk:nat-clean ( / r )
  (foreach r (cdar (vlr-reactors :vlr-command-reactor))
    (if (equal (vlr-data r) "PKTTC-NAT") (vl-catch-all-apply 'vlr-remove (list r)))
  )
)

;; *PKTTC_NAT* = (TEN_LENH da_ap_dung bien_can_dat bien_da_luu)
;; Bien duoc dat trong commandWillStart va tra trong commandEnded, tuc la nam TRONG buoc Undo cua lenh goc:
;; U sau lenh tra dung Layer hien hanh (truoc day dat bien truoc khi lenh chay nen U de lai CLAYER = layer chuan).
(defun pk:nat-start ( rx info / nm p )
  (setq nm (if (listp info) (strcase (car info)) ""))
  (if (and *PKTTC_NAT* (= nm (car *PKTTC_NAT*)) (not (cadr *PKTTC_NAT*)))
    (progn
      (foreach p (caddr *PKTTC_NAT*) (pk:safe-setvar (car p) (cdr p)))
      (setq *PKTTC_NAT* (list nm T nil (cadddr *PKTTC_NAT*)))
    )
  )
  (princ)
)

(defun pk:nat-done ( rx info / nm p )
  (setq nm (if (listp info) (strcase (car info)) ""))
  (if (and *PKTTC_NAT* (= nm (car *PKTTC_NAT*)) (cadr *PKTTC_NAT*))
    (progn
      (foreach p (cadddr *PKTTC_NAT*) (pk:safe-setvar (car p) (cdr p)))
      (setq *PKTTC_NAT* nil)
      (vl-catch-all-apply 'vlr-remove (list rx))
    )
  )
  (princ)
)

(defun pk:native ( natName cmdList varPairs / saved v p )
  (setq saved nil)
  (pk:nat-clean)
  (setq *PKTTC_NAT* nil)
  (foreach p varPairs
    (setq v (pk:safe-getvar (car p)))
    (if (not (null v)) (setq saved (cons (cons (car p) v) saved)))
  )
  (if saved
    (progn
      (setq *PKTTC_NAT* (list (strcase natName) nil varPairs saved))
      (vlr-command-reactor "PKTTC-NAT"
        '((:vlr-commandWillStart . pk:nat-start) (:vlr-commandEnded . pk:nat-done)
          (:vlr-commandCancelled . pk:nat-done) (:vlr-commandFailed . pk:nat-done)))
    )
  )
  (apply 'vl-cmdf cmdList)
  (princ)
)

;; ======================================================================================================================
;; PHAN 4: LENH TRA CUU NHANH THONG NHAT C:?? (THAY THE C:?? TRUNG LAP)
;; ======================================================================================================================

(defun c:?? ( / )
  (princ "\n================ PKTTC PT-CAD COMMAND INDEX ================")
  (princ "\n  111      : Khoi tao chuan PT-CAD (Layer, 4 TextStyle Arial, Dim D/DA3/DM, LTSCALE=1)")
  (princ "\n  RR       : Mo bang tra cuu lenh day du (DCL)")
  (princ "\n  SDS / DF : Chuan hoa Dimstyle / Chuyen nhanh Dimstyle theo ty le (D/DM/DA3)")
  (princ "\n  UP / SUP : Cap nhat Text (4 style Arial PT-CAD) + Dim + Block theo ty le / Viewport")
  (princ "\n  SL       : Gom Hatch/Text/Leader/Dim ve Layer chuan (AN-HATCH/AN-TEXT/AN-DIM)")
  (princ "\n  CLL/CLEL : Loc chon LINE theo chieu dai / Chuyen Leader ve AN-DIM")
  (princ "\n  STT/STT2 : Danh STT (Lee Mac) / Danh STT+Cong tru Text-Att-Dim")
  (princ "\n  HELP_TCD : Huong dan bo lenh Tinh cao do trac ngang (TCD, TCS, CNCD)")
  (princ "\n  HELP_DT  : Huong dan bo lenh Tinh dien tich (DT1..DT4, T1)")
  (princ "\n  HELP_STT2: Huong dan bo lenh STT2, FT, C1, C2, 1C")
  (princ "\n============================================================")
  (princ)
)

(princ "\n[PKTTC] Da nap 000_PKTTC_Runtime.lsp (He thong bat loi & Chuan PT-CAD).")
(princ)
