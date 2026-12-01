;;------------------------=={ Layer Director }==------------------------;;
;;  Lee Mac Layer Director v2.1 - Da cap nhat PT-CAD Master Layers      ;;
;;  (AN-TEXT, AN-DIM, AN-HATCH, GN-VPORT-NP, XR- prefix) & Headless-safe ;;
;;----------------------------------------------------------------------;;

(setq
layerdirector:data
   '(
;;  Command Pattern        |  Layer Name    | Description             | Colour | Linetype    | Lineweight | Plot | Plot Style
    ("[DM]TEXT,TEXT"         "AN-TEXT"        "Text Layer (PT-CAD)"     3       "Continuous"  25           1      nil)
    ("DIM*,*LEADER"          "AN-DIM"         "Dimension Layer"         8       "Continuous"  18           1      nil)
    ("HATCH,BHATCH,-HATCH"   "AN-HATCH"       "Hatch Layer"            252      "Continuous"  13           1      nil)
    ("*VPORT*"               "GN-VPORT-NP"    "Viewport No-Plot"       230      "Continuous"  13           0      nil)
    ("XLINE"                 "XLINE"          "Construction Lines"      12      "HIDDEN"       0           0      nil)
    )
layerdirector:forcelayprops nil
layerdirector:sysvars
   '(
    (cecolor         "bylayer")
    (celtype         "bylayer")
    (celweight       -1)
    (cetransparency  -1)
    )
layerdirector:xreflayer
  '("XR-" "" "XRef Layer (PT-CAD)" 251 "Continuous" 13 1 nil)
layerdirector:lspcommand nil
layerdirector:printcommand nil
)

(defun c:ldon  nil (LM:layerdirector  t ))
(defun c:ldoff nil (LM:layerdirector nil))

(if layerdirector:sysvars
  (setq layerdirector:sysvars
    (apply 'mapcar
      (cons 'list
        (vl-remove-if-not '(lambda ( x ) (getvar (car x)))
          layerdirector:sysvars
        )
      )
    )
  )
)

(defun LM:layerdirector ( on )
  (foreach grp (vlr-reactors :vlr-command-reactor :vlr-lisp-reactor)
    (foreach obj (cdr grp)
      (if (= "LM:layerdirector" (vlr-data obj))
        (vlr-remove obj)
      )
    )
  )
  (or
    (and on
      (vlr-command-reactor "LM:layerdirector"
        '(
          (:vlr-commandwillstart . LM:layerdirector:set)
          (:vlr-commandended     . LM:layerdirector:reset)
          (:vlr-commandcancelled . LM:layerdirector:reset)
          (:vlr-commandfailed    . LM:layerdirector:reset)
        )
      )
      (vlr-lisp-reactor "LM:layerdirector"
        '(
          (:vlr-lispwillstart . LM:layerdirector:set)
          (:vlr-lispended     . LM:layerdirector:reset)
          (:vlr-lispcancelled . LM:layerdirector:reset)
        )
      )
      (princ "\nLayer Director enabled (PT-CAD Master Layers).")
    )
    (princ "\nLayer Director disabled.")
  )
  (princ)
)

(defun LM:layerdirector:lispcommand ( str )
  (if (wcmatch str "(C:*)") (substr str 4 (- (strlen str) 4)) str)
)

(defun LM:layerdirector:set ( obj arg / lst tmp )
  (if (and (or layerdirector:lspcommand (not layerdirector:lspflg))
           (setq arg (car arg))
           (setq arg (LM:layerdirector:lispcommand (strcase arg)))
           (not (wcmatch arg "U,UNDO,NUDGE,3DORBITTRANSPARENT,SETVAR"))
      )
    (progn
      (setq layerdirector:lspflg (= ':vlr-lispwillstart (vlr-current-reaction-name)))
      (if (and (setq lst (cdar (vl-member-if '(lambda ( x ) (wcmatch arg (strcase (car x)))) layerdirector:data)))
               (setq tmp (LM:layerdirector:createlayer lst))
               (zerop (logand 1 (cdr (assoc 70 tmp))))
          )
        (progn
          (setq layerdirector:oldlayer (cons (getvar 'clayer) layerdirector:oldlayer)
                layerdirector:oldvars  (cons (mapcar 'getvar (car layerdirector:sysvars)) layerdirector:oldvars)
          )
          (if layerdirector:sysvars
            (apply 'mapcar (cons 'setvar layerdirector:sysvars))
          )
          (setvar 'clayer (car lst))
        )
      )
      (if (and (= 'list (type layerdirector:xreflayer)) (wcmatch arg "XATTACH,CLASSICXREF"))
        (setq layerdirector:entlast (LM:layerdirector:entlast))
      )
      (if layerdirector:printcommand (print arg))
    )
  )
  (princ)
)

(defun LM:layerdirector:reset ( obj arg / ent lay tmp var )
  (if (member (vlr-current-reaction-name) '(:vlr-lispended :vlr-lispcancelled))
    (setq layerdirector:lspflg nil)
  )
  (if (and (or layerdirector:lspcommand (not layerdirector:lspflg))
           (or (null (car arg)) (not (wcmatch (strcase (car arg)) "U,UNDO,NUDGE,3DORBITTRANSPARENT,SETVAR")))
      )
    (progn
      (if (= 'list (type layerdirector:oldlayer))
        (setq lay (car layerdirector:oldlayer)
              layerdirector:oldlayer (cdr layerdirector:oldlayer)
        )
        (setq layerdirector:oldlayer nil)
      )
      (if
        (and
          (= 'str (type lay))
          (setq tmp (tblsearch "layer" lay))
          (zerop (logand 1 (cdr (assoc 70 tmp))))
        )
        (setvar 'clayer lay)
      )
      (if (= 'list (type layerdirector:oldvars))
        (setq var (car layerdirector:oldvars)
              layerdirector:oldvars (cdr layerdirector:oldvars)
        )
        (setq layerdirector:oldvars nil)
      )
      (if (= 'list (type var))
        (mapcar 'setvar (car layerdirector:sysvars) var)
      )
      (if
        (and
          (car arg)
          (= 'list (type layerdirector:xreflayer))
          (wcmatch (strcase (car arg)) "XATTACH,CLASSICXREF")
          (if (= 'ename (type (setq ent layerdirector:entlast)))
            (setq ent (entnext ent))
            (setq ent (entnext))
          )
        )
        (while ent
          (LM:layerdirector:xreflayer ent layerdirector:xreflayer)
          (setq ent (entnext ent))
        )
      )
      (setq layerdirector:entlast nil)
    )
  )
  (princ)
)

(defun LM:layerdirector:xreflayer ( ent lst / enx lay obj xrf )
  (if
    (and
      (setq enx (entget ent))
      (= "INSERT" (cdr (assoc 0 enx)))
      (setq xrf (cdr (assoc 2 enx))
            lay (strcat (car lst) xrf (cadr lst))
      )
      (= 4 (logand 4 (cdr (assoc 70 (tblsearch "block" xrf)))))
      (LM:layerdirector:createlayer (cons lay (cddr lst)))
      (setq obj (vlax-ename->vla-object ent))
      (vlax-write-enabled-p obj)
    )
    (vla-put-layer obj lay)
  )
)

(defun LM:layerdirector:entlast ( / ent tmp )
  (if (setq ent (entlast))
    (while (setq tmp (entnext ent)) (setq ent tmp))
  )
  ent
)

(defun LM:layerdirector:createlayer ( lst / def )
  (if (or layerdirector:forcelayprops (not (setq def (tblsearch "layer" (car lst)))))
    (apply
      '(lambda ( lay des col ltp lwt plt pst / dic )
        ( (lambda ( def / ent )
            (if (setq ent (tblobjname "layer" (car lst)))
              (entmod (cons (cons -1 ent) def))
              (entmake def)
            )
          )
          (vl-list*
            '(000 . "LAYER")
            '(100 . "AcDbSymbolTableRecord")
            '(100 . "AcDbLayerTableRecord")
            '(070 . 0)
            (cons 002 lay)
            (cons 062 (if (< 0 col 256) col 7))
            (cons 006 (if (LM:layerdirector:loadlinetype ltp) ltp "Continuous"))
            (cons 370 (if (or (= -3 lwt) (<= 0 lwt 211)) lwt -3))
            (cons 290 plt)
            (append
              (if (and (= 'str (type pst))
                       (zerop (getvar 'pstylemode))
                       (setq dic (dictsearch (namedobjdict) "acad_plotstylename"))
                       (setq dic (dictsearch (cdr (assoc -1 dic)) pst))
                  )
                (list (cons 390 (cdr (assoc -1 dic))))
              )
              (if (and des (/= "" des))
                (progn (regapp "AcAecLayerStandard")
                  (list
                    (list -3
                      (list
                        "AcAecLayerStandard"
                        '(1000 . "")
                        (cons 1000 des)
                      )
                    )
                  )
                )
              )
            )
          )
        )
      )
      lst
    )
    def
  )
)

(defun LM:layerdirector:loadlinetype ( ltp / doc )
  (cond
    ((tblsearch "ltype" ltp) ltp)
    ((setq doc (pk:get-actdoc))
      (vl-some
        '(lambda ( lin )
          (vl-catch-all-apply 'vla-load
            (list (vla-get-linetypes doc) ltp lin)
          )
          (tblsearch "ltype" ltp)
        )
        (vl-remove-if
          '(lambda ( x )
            (member (strcase x t)
              (if (zerop (getvar 'measurement))
                '("acadiso.lin" "iso.lin")
                '("acad.lin" "default.lin")
              )
            )
          )
          (apply 'append
            (mapcar
              '(lambda ( dir ) (vl-directory-files dir "*.lin" 1))
              (vl-remove "" (LM:layerdirector:str->lst (getenv "ACAD") ";"))
            )
          )
        )
      )
      (if (tblsearch "ltype" ltp) ltp nil)
    )
    (T (pk:load-linetype ltp))
  )
)

(defun LM:layerdirector:str->lst ( str del / pos )
  (if (setq pos (vl-string-search del str))
    (cons (substr str 1 pos) (LM:layerdirector:str->lst (substr str (+ pos 1 (strlen del))) del))
    (list str)
  )
)

((lambda ( )
  (vl-load-com)
  (if (= 'list (type s::startup))
    (if (not (member '(LM:layerdirector t) s::startup))
      (setq s::startup (append s::startup '((LM:layerdirector t))))
    )
    (defun-q s::startup nil (LM:layerdirector t))
  )
  (princ)
))
