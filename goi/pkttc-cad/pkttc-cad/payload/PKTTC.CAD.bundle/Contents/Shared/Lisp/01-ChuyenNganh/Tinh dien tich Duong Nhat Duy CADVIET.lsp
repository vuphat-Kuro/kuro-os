(setq 3Duy_alert
       (strcat
	 "LISP Tinh dien tich"
	 "\nNguoi viet: 3Duy"
	 "\nLenh thuc hien:"
	 "\n        T1 - Thiet lap"
	 "\n        DT1 - Tinh dien tich pick diem - 1 diem"
	 "\n        DT2 - Tinh dien tich pick diem - nhieu diem"
	 "\n        DT3 - Tinh dien tich doi tuong - don le"
	 "\n        DT4 - Tinh dien tich doi tuong - cong gop"
	 )
      )

;(alert 3Duy_alert)
(defun C:HELP_DT () (alert 3Duy_alert) (princ))
(vl-load-com)

;TINH DIEN TICH PICK DIEM - 1 DIEM
(defun C:dt1 ( / AREA ENT ENT_LAST PT STR)
  (pk:begin "DT1" '("CMDECHO" "DIMZIN") T nil)
  (setvar "CMDECHO" 0)
  (setq ent_last (entlast))
  (while (entnext ent_last) (setq ent_last (entnext ent_last)))
  (while (setq pt (getpoint))
    (command "-HATCH" "P" "S" pt "")
    (setq ent (entlast))
    (setq area 0.00)
    (if (and (not (eq ent ent_last)) (= (cdr (assoc 0 (entget ent))) "HATCH"))
      (progn
	(vl-catch-all-error-p (vl-catch-all-apply (function (lambda () (setq area (vlax-get (vlax-ename->vla-object ent) 'area))))))
	(entdel ent)
	)
      )
    (setq str (tdt_convert area 3DUY-TDT-UNIT 3DUY-TDT-FACTOR 3DUY-TDT-PRECISION 3DUY-TDT-PREFIX 3DUY-TDT-SUFFIX 3DUY-TDT-COMMA 3DUY-TDT-SWAP 3DUY-TDT-ZERO))
    (if (= 3DUY-TDT-BLOCK 1)
      (mk_insert
	3DUY-TDT-BLOCK-NAME
	(trans pt 1 0)
	(getvar "CLAYER")
	3DUY-TDT-SCALE
	0
	(list (cons 3DUY-TDT-TAG-NAME str))
	nil
	)
      (mk_text
	str
	(trans pt 1 0)
	(getvar "CLAYER")
	(if (and (= 3DUY-TDT-AUTO 0) 3DUY-TDT-STYLE-NAME) 3DUY-TDT-STYLE-NAME (getvar "TEXTSTYLE"))
	(if (= 3DUY-TDT-AUTO 1) (/ (getvar "VIEWSIZE") 50) 3DUY-TDT-HEIGHT)
	3DUY-TDT-WIDTH
	0
	acAlignmentMiddleCenter
	)
      )
    )
  (pk:end)
  (princ)
  )

;TINH DIEN TICH PICK DIEM - NHIEU DIEM
(defun C:dt2 ( / AREA ENT_LAST STR SUM)
  (pk:begin "DT2" '("CMDECHO" "HPISLANDDETECTIONMODE" "HPISLANDDETECTION" "DIMZIN") T nil)
  (setvar "CMDECHO" 0)
  (setvar "HPISLANDDETECTIONMODE" 1)
  (setvar "HPISLANDDETECTION" 0)
  (setq ent_last (entlast))
  (while (entnext ent_last) (setq ent_last (entnext ent_last)))
  (command "-HATCH" "P" "S")
  (while (> (logand (getvar "CMDACTIVE") 3) 0)
    (command pause)
    )
  (setq sum 0.00)
  (while (setq ent_last (entnext ent_last))
    (if (= (cdr (assoc 0 (entget ent_last))) "HATCH")
      (progn
	(if (vl-catch-all-error-p (vl-catch-all-apply (function (lambda () (setq area (vlax-get (vlax-ename->vla-object ent_last) 'area))))))
	  (setq area 0.00)
	  )
	(setq sum (+ sum area))
	)
      )
    (entdel ent_last)
    )
  (setq str (tdt_convert sum 3DUY-TDT-UNIT 3DUY-TDT-FACTOR 3DUY-TDT-PRECISION 3DUY-TDT-PREFIX 3DUY-TDT-SUFFIX 3DUY-TDT-COMMA 3DUY-TDT-SWAP 3DUY-TDT-ZERO))
  (mk_text1
    3DUY-TDT-BLOCK
    str
    (nentsel "\nChon vi tri xuat ket qua")
    (getvar "CLAYER")
    (if (and (= 3DUY-TDT-AUTO 0) 3DUY-TDT-STYLE-NAME) 3DUY-TDT-STYLE-NAME (getvar "TEXTSTYLE"))
    (if (= 3DUY-TDT-AUTO 1) (/ (getvar "VIEWSIZE") 50) 3DUY-TDT-HEIGHT)
    3DUY-TDT-WIDTH
    0
    acAlignmentMiddleCenter
    3DUY-TDT-BLOCK-NAME
    3DUY-TDT-SCALE
    (list (cons 3DUY-TDT-TAG-NAME str))
    nil
    )
  (pk:end)
  (princ)
  )

;TINH DIEN TICH NHIEU DOI TUONG - RIENG LE
(defun C:dt3 ( / AREA ELST ENT LAYER PT STR)
  (pk:begin "DT3" '("CMDECHO" "DIMZIN") T nil)
  (setvar "CMDECHO" 0)
  (setq elst (vl-remove-if 'listp (mapcar 'cadr (if (ssget) (ssnamex (ssget "_P"))))))
  (foreach ent elst
    (if (not (vl-catch-all-error-p (vl-catch-all-apply (function (lambda () (setq area (vlax-get (vlax-ename->vla-object ent) 'area)))))))
      (progn
	(setq pt (car (boundingbox ent)))
	(setq layer (cdr (assoc 8 (entget ent))))
	(setq str (tdt_convert area 3DUY-TDT-UNIT 3DUY-TDT-FACTOR 3DUY-TDT-PRECISION 3DUY-TDT-PREFIX 3DUY-TDT-SUFFIX 3DUY-TDT-COMMA 3DUY-TDT-SWAP 3DUY-TDT-ZERO))
	(if (= 3DUY-TDT-BLOCK 1)
	  (mk_insert
	    3DUY-TDT-BLOCK-NAME
	    pt
	    (if (= 3DUY-TDT-LAYER-CUR 1) (getvar "CLAYER") layer)
	    3DUY-TDT-SCALE
	    0
	    (list (cons 3DUY-TDT-TAG-NAME str))
	    nil
	    )
	  (mk_text
	    str
	    pt
	    (if (= 3DUY-TDT-LAYER-CUR 1) (getvar "CLAYER") layer)
	    (if (and (= 3DUY-TDT-AUTO 0) 3DUY-TDT-STYLE-NAME) 3DUY-TDT-STYLE-NAME (getvar "TEXTSTYLE"))
	    (if (= 3DUY-TDT-AUTO 1) (/ (getvar "VIEWSIZE") 50) 3DUY-TDT-HEIGHT)
	    3DUY-TDT-WIDTH
	    0
	    acAlignmentMiddleCenter
	    )
	  )
	)
      )
    )
  (pk:end)
  (princ)
  )

;TINH DIEN TICH NHIEU DOI TUONG - CONG GOP
(defun C:dt4 ( / AREA ELST ENT STR SUM)
  (pk:begin "DT4" '("CMDECHO" "DIMZIN") T nil)
  (setvar "CMDECHO" 0)
  (setq elst (vl-remove-if 'listp (mapcar 'cadr (if (ssget) (ssnamex (ssget "_P"))))))
  (setq sum 0.00)
  (foreach ent elst
    (if (not (vl-catch-all-error-p (vl-catch-all-apply (function (lambda () (setq area (vlax-get (vlax-ename->vla-object ent) 'area)))))))
      (setq sum (+ sum area))
      )
    )
  (setq str (tdt_convert sum 3DUY-TDT-UNIT 3DUY-TDT-FACTOR 3DUY-TDT-PRECISION 3DUY-TDT-PREFIX 3DUY-TDT-SUFFIX 3DUY-TDT-COMMA 3DUY-TDT-SWAP 3DUY-TDT-ZERO))
  (mk_text1
    3DUY-TDT-BLOCK
    str
    (nentsel "\nChon vi tri xuat ket qua")
    (getvar "CLAYER")
    (if (and (= 3DUY-TDT-AUTO 0) 3DUY-TDT-STYLE-NAME) 3DUY-TDT-STYLE-NAME (getvar "TEXTSTYLE"))
    (if (= 3DUY-TDT-AUTO 1) (/ (getvar "VIEWSIZE") 50) 3DUY-TDT-HEIGHT)
    3DUY-TDT-WIDTH
    0
    acAlignmentMiddleCenter
    3DUY-TDT-BLOCK-NAME
    3DUY-TDT-SCALE
    (list (cons 3DUY-TDT-TAG-NAME str))
    nil
    )
  (pk:end)
  (princ)
  )

;THIET LAP
(defun C:t1 ( / DCH DCL FLAG LST_BLOCK LST_STYLE PATH STR SYM TMP)
  (if (setq tmp (getvar 'roamablerootprefix))
    (setq path (strcat (vl-string-right-trim "\\" (vl-string-translate "/" "\\" tmp)) "\\Support"))
    (setq path (vl-string-right-trim "\\" (vl-string-translate "/" "\\" (getvar 'tempprefix))))
    )
  (setq dcl (strcat path "\\TDT" ".dcl"))
  (cond
    ((not (tdt_write_dcl dcl))
     (princ "\nDCL file could not be written.")
     )
    ((<= (setq dch (load_dialog dcl)) 0)
     (princ "\nDCL file could not be loaded.")
     )
    (t
     (progn
       (setq flag 2)
       (while (> flag 1)
	 (if (not (new_dialog "TDT" dch))
	   (progn
	     (princ "\nProgram dialog could not be loaded.")
	     (exit)
	     )
	   )
	 (setq lst_block (tbl_lst "BLOCK"))
	 (setq 3DUY-TDT-NAME (float (if (vl-position 3DUY-TDT-BLOCK-NAME lst_block) (vl-position 3DUY-TDT-BLOCK-NAME lst_block) 0)))
	 (start_list "3DUY-TDT-NAME" 3)
	 (mapcar 'add_list lst_block)
	 (end_list)
	 (setq lst_style (tbl_lst "STYLE"))
	 (setq 3DUY-TDT-STYLE (float (if (vl-position 3DUY-TDT-STYLE-NAME lst_style) (vl-position 3DUY-TDT-STYLE-NAME lst_style) 0)))
	 (start_list "3DUY-TDT-STYLE" 3)
	 (mapcar 'add_list lst_style)
	 (end_list)
	 (mapcar '(lambda (sym) (set_tile (vl-symbol-name sym) (vl-string-right-trim "." (vl-string-right-trim "0" (rtos (eval sym) 2 8))))) 3DUY-TDT-SYMBOL-REAL)
	 (mapcar '(lambda (sym) (set_tile (vl-symbol-name sym) (eval sym))) 3DUY-TDT-SYMBOL-STRING)
	 (tdt_hide nil)
	 (tdt_gettag)
	 (if 3DUY-TDT-TAG (set_tile "3DUY-TDT-TAG" (rtos 3DUY-TDT-TAG 2 0)))
	 (mode_tile "3DUY-TDT-PREVIEW" 1)
	 (set_tile "3DUY-TDT-PREVIEW" (tdt_convert 1234.56 1 1 (atoi (get_tile "3DUY-TDT-PRECISION")) (get_tile "3DUY-TDT-PREFIX") (get_tile "3DUY-TDT-SUFFIX") (atof (get_tile "3DUY-TDT-COMMA")) (atof (get_tile "3DUY-TDT-SWAP")) (atof (get_tile "3DUY-TDT-ZERO"))))
	 (mapcar
	   '(lambda (str) (action_tile str (vl-prin1-to-string '(set_tile "3DUY-TDT-PREVIEW" (tdt_convert 1234.56 1 1 (atoi (get_tile "3DUY-TDT-PRECISION")) (get_tile "3DUY-TDT-PREFIX") (get_tile "3DUY-TDT-SUFFIX") (atof (get_tile "3DUY-TDT-COMMA")) (atof (get_tile "3DUY-TDT-SWAP")) (atof (get_tile "3DUY-TDT-ZERO")))))))
	   (list "3DUY-TDT-PRECISION" "3DUY-TDT-PREFIX" "3DUY-TDT-SUFFIX" "3DUY-TDT-COMMA" "3DUY-TDT-SWAP" "3DUY-TDT-ZERO")
	   )
	 (action_tile "3DUY-TDT-BLOCK" "(tdt_hide 1)")
	 (action_tile "3DUY-TDT-TEXT" "(tdt_hide 2)")
	 (action_tile "3DUY-TDT-AUTO" "(tdt_hide nil)")
	 (action_tile "3DUY-TDT-NAME" "(tdt_gettag)")
	 (action_tile "3DUY-TDT-SELECT" "(tdt_savevar 2)")
	 (action_tile "accept" "(tdt_savevar 1)")
	 (action_tile "cancel" "(done_dialog)")
	 (if (= (setq flag (start_dialog)) 2)
	   (progn
	     (setq 3DUY-TDT-BLOCK-NAME (vla-get-effectivename (vlax-ename->vla-object (ent_pick "INSERT" "Select Block"))))
	     (setq 3DUY-TDT-TAG 0)
	     )
	   )
	 )
       (unload_dialog dch)
       )
     )
    )
  (princ)
  )

;TDT - SAVE VAR
(defun tdt_savevar (flag)
  (cond
    ((<= (atof (get_tile "3DUY-TDT-SCALE")) 0) (alert "\nNh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TDT-SCALE" 2))
    ((<= (atof (get_tile "3DUY-TDT-HEIGHT")) 0) (alert "\nNh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TDT-HEIGHT" 2))
    ((<= (atof (get_tile "3DUY-TDT-WIDTH")) 0) (alert "\nNh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TDT-WIDTH" 2))
    ((<= (atof (get_tile "3DUY-TDT-FACTOR")) 0) (alert "\nNh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TDT-FACTOR" 2))
    ((< (atof (get_tile "3DUY-TDT-PRECISION")) 0) (alert "\nNh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TDT-PRECISION" 2))
    ((and (<= flag 1) (= (atof (get_tile "3DUY-TDT-BLOCK")) 1) (not 3DUY-TDT-TAG-LIST)) (alert "\nCh\\U+01B0a ch\\U+1ECDn Tag !"))
    ((and (= flag 2) (not (tbl_lst "BLOCK"))) (alert "\nB\\U+1EA3n v\\U+1EBD không có Block !"))
    (t
     (progn
       (mapcar '(lambda (sym) (set sym (atof (get_tile (vl-symbol-name sym))))) 3DUY-TDT-SYMBOL-REAL)
       (mapcar '(lambda (sym) (set sym (get_tile (vl-symbol-name sym)))) 3DUY-TDT-SYMBOL-STRING)
       (if (tbl_lst "BLOCK") (setq 3DUY-TDT-BLOCK-NAME (nth (fix 3DUY-TDT-NAME) (tbl_lst "BLOCK"))))
       (setq 3DUY-TDT-STYLE-NAME (nth (fix 3DUY-TDT-STYLE) (tbl_lst "STYLE")))
       (if 3DUY-TDT-TAG-LIST (setq 3DUY-TDT-TAG-NAME (nth (fix 3DUY-TDT-TAG) 3DUY-TDT-TAG-LIST)))
       (setq 3DUY-TDT-PRECISION (fix 3DUY-TDT-PRECISION))
       (setq 3DUY-TDT-UNIT (cond
			     ((= 3DUY-TDT-UNIT-MM 1) 0.000001)
			     ((= 3DUY-TDT-UNIT-CM 1) 0.0001)
			     ((= 3DUY-TDT-UNIT-DM 1) 0.01)
			     ((= 3DUY-TDT-UNIT-M 1) 1)
			     ((= 3DUY-TDT-UNIT-DAM 1) 100)
			     ((= 3DUY-TDT-UNIT-HM 1) 10000)
			     ((= 3DUY-TDT-UNIT-KM 1) 1000000)
			     (t 1)
			     ))
       (done_dialog flag)
       )
     )
    )
  )

;TDT - HIDE BLK/TXT
(defun tdt_hide (button)
  (if (= button 1) (set_tile "3DUY-TDT-TEXT" "0"))
  (if (= button 2) (set_tile "3DUY-TDT-BLOCK" "0"))
  (if (= (get_tile "3DUY-TDT-BLOCK") "1")
    (progn
      (set_tile "3DUY-TDT-TEXT" "0")
      (mode_tile "3DUY-TDT-SELECT" 0)
      (mode_tile "3DUY-TDT-NAME" 0)
      (mode_tile "3DUY-TDT-TAG" 0)
      (mode_tile "3DUY-TDT-SCALE" 0)
      (mode_tile "3DUY-TDT-AUTO" 1)
      (mode_tile "3DUY-TDT-STYLE" 1)
      (mode_tile "3DUY-TDT-HEIGHT" 1)
      (mode_tile "3DUY-TDT-WIDTH" 1)
      )
    (progn
      (set_tile "3DUY-TDT-BLOCK" "0")
      (mode_tile "3DUY-TDT-SELECT" 1)
      (mode_tile "3DUY-TDT-NAME" 1)
      (mode_tile "3DUY-TDT-TAG" 1)
      (mode_tile "3DUY-TDT-SCALE" 1)
      (mode_tile "3DUY-TDT-AUTO" 0)
      (if (= (get_tile "3DUY-TDT-AUTO") "1")
	(progn
	  (mode_tile "3DUY-TDT-STYLE" 1)
	  (mode_tile "3DUY-TDT-HEIGHT" 1)
	  (mode_tile "3DUY-TDT-WIDTH" 1)
	  )
	(progn
	  (mode_tile "3DUY-TDT-STYLE" 0)
	  (mode_tile "3DUY-TDT-HEIGHT" 0)
	  (mode_tile "3DUY-TDT-WIDTH" 0)
	  )
	)
      )
    )
  )

;TDT - BLOCK NAME/TAG
(defun tdt_gettag ( / blk ent lst)
  (if (tbl_lst "BLOCK")
    (progn
      (setq blk (nth (atoi (get_tile "3DUY-TDT-NAME")) (tbl_lst "BLOCK")))
      (setq ent (mk_insert blk '(0 0) "0" 1 0 nil nil))
      (setq 3DUY-TDT-TAG-LIST (mapcar 'car (att_get ent)))
      (entdel ent)
      (start_list "3DUY-TDT-TAG" 3)
      (if 3DUY-TDT-TAG-LIST (mapcar 'add_list 3DUY-TDT-TAG-LIST))
      (end_list)
      (set_tile "3DUY-TDT-TAG" "0.0")
      )
    )
  )

;TDT - NUM CONVERT
(defun tdt_convert (num unit factor precision prefix sufix comma swap zero / str)
  (setq num (* num unit factor))
  (if (< precision 0) (setq precision 0))
  (setq precision (fix precision))
  (if (= comma 1)
    (setq str (rtoc num precision))
    (setq str (rtos num 2 precision))
    )
  (if (= zero 1)
    (setq str (vl-string-right-trim "." (vl-string-right-trim "0" str)))
    )
  (if (= swap 1)
    (setq str (vl-string-translate ",." ".," str))
    )
  (strcat prefix str sufix)
  )

;TDT - SETVAR
(defun tdt_setvar ()
  (setq 3DUY-TDT-DEFAULT-REAL
	 '(
	   (3DUY-TDT-BLOCK . 0)
	   (3DUY-TDT-NAME . 0)
	   (3DUY-TDT-TAG . 0)
	   (3DUY-TDT-SCALE . 1)
	   (3DUY-TDT-TEXT . 1)
	   (3DUY-TDT-AUTO . 1)
	   (3DUY-TDT-STYLE . 0)
	   (3DUY-TDT-HEIGHT . 1)
	   (3DUY-TDT-WIDTH . 1)
	   (3DUY-TDT-UNIT-MM . 0)
	   (3DUY-TDT-UNIT-CM . 0)
	   (3DUY-TDT-UNIT-DM . 0)
	   (3DUY-TDT-UNIT-M . 1)
	   (3DUY-TDT-UNIT-DAM . 0)
	   (3DUY-TDT-UNIT-HM . 0)
	   (3DUY-TDT-UNIT-KM . 0)
	   (3DUY-TDT-FACTOR . 1)
	   (3DUY-TDT-PRECISION . 2)
	   (3DUY-TDT-LAYER-CUR . 1)
	   (3DUY-TDT-LAYER-OBJ . 0)
	   (3DUY-TDT-COMMA . 0)
	   (3DUY-TDT-SWAP . 0)
	   (3DUY-TDT-ZERO . 0)
	   )
	)
  (setq 3DUY-TDT-DEFAULT-STRING
	 '(
	   (3DUY-TDT-PREFIX . "")
	   (3DUY-TDT-SUFFIX . "")
	   )
	)
  (setq 3DUY-TDT-UNIT 1)
  (setq 3DUY-TDT-SYMBOL-REAL (mapcar 'car 3DUY-TDT-DEFAULT-REAL))
  (setq 3DUY-TDT-SYMBOL-STRING (mapcar 'car 3DUY-TDT-DEFAULT-STRING))
  (mapcar '(lambda (lst) (if (not (eval (car lst))) (set (car lst) (cdr lst)))) 3DUY-TDT-DEFAULT-REAL)
  (mapcar '(lambda (lst) (if (not (eval (car lst))) (set (car lst) (cdr lst)))) 3DUY-TDT-DEFAULT-STRING)
  (princ)
  )
(tdt_setvar)

;TDT - DCL
(defun tdt_write_dcl ( dcl / des )
  (setq des (open dcl "w"))
     (foreach x
	      '(
		"TDT:"
		"dialog"
		"	{"
		"	label = \"Thi\\U+1EBFt l\\U+1EADp\";"
		"	: column"
		"		{"
		"		: boxed_row"
		"			{"
		"			label = \"\\U+0110\\U+1ED1i t\\U+01B0\\U+1EE3ng ghi di\\U+1EC7n tích\";"
		"			: boxed_column"
		"				{"
		"				: radio_button { key = \"3DUY-TDT-BLOCK\"; label = \"Block\"; }"
		"				: button { key = \"3DUY-TDT-SELECT\"; label = \"Select Block\"; }"
		"				: popup_list { key = \"3DUY-TDT-NAME\"; label = \"Name\"; edit_width = 20; }"
		"				: popup_list { key = \"3DUY-TDT-TAG\"; label = \"Tag\"; edit_width = 20; }"
		"				: edit_box { key = \"3DUY-TDT-SCALE\"; label = \"Scale\"; edit_width = 7; }"
		"				spacer_1;"
		"				}"
		"			: boxed_column"
		"				{"
		"				: radio_button { key = \"3DUY-TDT-TEXT\"; label = \"Text\"; }"
		"				: toggle { key = \"3DUY-TDT-AUTO\"; label = \"Auto\"; }"
		"				: popup_list { key = \"3DUY-TDT-STYLE\"; label = \"Style\"; edit_width = 15; }"
		"				: edit_box { key = \"3DUY-TDT-HEIGHT\"; label = \"Cao ch\\U+1EEF\"; edit_width = 7; }"
		"				: edit_box { key = \"3DUY-TDT-WIDTH\"; label = \"R\\U+1ED9ng ch\\U+1EEF\"; edit_width = 7; }"
		"				spacer_1;"
		"				}"
		"			}"
		"		: boxed_row"
		"			{"
		"			label = \"Thông s\\U+1ED1 ghi di\\U+1EC7n tích\";"
		"			: column"
		"				{"
		"				: boxed_row"
		"					{"
		"					label = \"T\\U+1EF7 l\\U+1EC7 b\\U+1EA3n v\\U+1EBD\";"
		"					: radio_button { key = \"3DUY-TDT-UNIT-MM\"; label = \"mm\"; }"
		"					: radio_button { key = \"3DUY-TDT-UNIT-CM\"; label = \"cm\"; }"
		"					: radio_button { key = \"3DUY-TDT-UNIT-DM\"; label = \"dm\"; }"
		"					: radio_button { key = \"3DUY-TDT-UNIT-M\"; label = \"m (1:1)\"; }"
		"					: radio_button { key = \"3DUY-TDT-UNIT-DAM\"; label = \"dam\"; }"
		"					: radio_button { key = \"3DUY-TDT-UNIT-HM\"; label = \"hm\"; }"
		"					: radio_button { key = \"3DUY-TDT-UNIT-KM\"; label = \"km\"; }"
		"					}"
		"				: row"
		"					{"
		"					: column"
		"						{"
		"						: edit_box { key = \"3DUY-TDT-FACTOR\"; label = \"H\\U+1EC7 s\\U+1ED1\"; edit_width = 7; }"
		"						: edit_box { key = \"3DUY-TDT-PRECISION\"; label = \"Ph\\U+1EA7n th\\U+1EADp phân\"; edit_width = 7; }"
		"						: edit_box { key = \"3DUY-TDT-PREFIX\"; label = \"Ti\\U+1EC1n t\\U+1ED1\"; edit_width = 7; }"
		"						: edit_box { key = \"3DUY-TDT-SUFFIX\"; label = \"H\\U+1EADu t\\U+1ED1\"; edit_width = 7; }"
		"						: edit_box { key = \"3DUY-TDT-PREVIEW\"; label = \"K\\U+1EBFt qu\\U+1EA3\"; edit_width = 15; }"
		"						}"
		"					spacer_1;"
		"					: column"
		"						{"
		"						: boxed_column"
		"							{"
		"							label = \"Layer\";"
		"							: radio_button { key = \"3DUY-TDT-LAYER-CUR\"; label = \"Hi\\U+1EC7n hành\"; }"
		"							: radio_button { key = \"3DUY-TDT-LAYER-OBJ\"; label = \"Theo \\U+0111\\U+1ED1i t\\U+01B0\\U+1EE3ng\"; }"
		"							}"
		"						: toggle { key = \"3DUY-TDT-COMMA\"; label = \"D\\U+1EA5u ph\\U+1EA9y ng\\U+0103n cách hàng nghìn\"; }"
		"						: toggle { key = \"3DUY-TDT-SWAP\"; label = \"\\U+0110\\U+1EA3o ng\\U+01B0\\U+1EE3c d\\U+1EA5u ch\\U+1EA5m, d\\U+1EA5u ph\\U+1EA9y\"; }"
		"						: toggle { key = \"3DUY-TDT-ZERO\"; label = \"B\\U+1ECF s\\U+1ED1 0 th\\U+1EEBa ph\\U+1EA7n th\\U+1EADp phân\"; }"
		"						}"
		"					}"
		"				}"
		"			}"
		"		: boxed_column"
		"			{"
		"			label = \"Tác gi\\U+1EA3\";"
		"			: text { key = \"3DUY-TACGIA\"; value = \"3Duy\"; }"
		"			: text { key = \"3DUY-PHONE\"; value = \"Phone: 0922161194\"; }"
		"			: text { key = \"3DUY-EMAIL\"; value = \"Email: 3Duy3Duy@gmail.com\"; }"
		"			}"
		"		ok_cancel;"
		"		}"
		"	}"
		)
       (write-line x des)
       )
  (setq des (close des))
  (while (not (findfile dcl)))
  dcl
  )

;; Global *error* removed (managed safely by pk:begin/pk:end per command).

;-----

;---------- TAO DOI TUONG ----------;

;MAKE TEXT
(defun mk_text (str pt layer style height width rotation justify / ent obj)
  (setq ent
	 (entmakex
	   (list
	     (cons 0 "TEXT")
	     (cons 100 "AcDbEntity")
	     (cons 100 "AcDbText")
	     (cons 8 layer)
	     (cons 1 str)
	     (cons 7 style)
	     (cons 10 pt)
	     (cons 11 pt)
	     (cons 40 height)
	     (cons 41 width)
	     (cons 50 rotation)
	     )))
  (setq obj (vlax-ename->vla-object ent))
  (if (and justify (/= justify acAlignmentLeft))
    (progn
      (vla-put-alignment obj justify)
      (vla-put-TextAlignmentPoint obj (vlax-3d-point pt))
      )
    )
  ent
  )

;MAKE TEXT1
(defun mk_text1 (flag str get layer style height width rotation justify block scale attribute dynamic / ent entx lst pt)
  (if get
    (progn
      (setq ent (car get))
      (setq pt (trans (cadr get) 1 0))
      (setq lst (entget ent))
      (setq entx (last (last get)))
      )
    (setq pt (trans (car (cdr (grread t))) 1 0))
    )
  (cond
    ((not get)
     (if (= flag 1)
       (mk_insert block pt layer scale rotation attribute dynamic)
       (mk_text str pt layer style height width rotation justify)
       )
     )
    ((wcmatch (cdr (assoc 0 lst)) "ATTRIB,*TEXT,*DIMENSION")
     (progn
      (if (wcmatch (cdr (assoc 0 lst)) "*TEXT")
	(if (assoc 62 lst)
	  (setq lst (subst (cons 62 1) (assoc 62 lst) lst))
	  (setq lst (append lst (list (cons 62 1))))
	  )
	)
       (if (= (type entx) 'ENAME)
	 (if (wcmatch (cdr (assoc 0 (entget entx))) "*DIMENSION")
	   (setq lst (entget entx))
	   )
	 )
       (entmod (setq lst (subst (cons 1 str) (assoc 1 lst) lst)))
       (entupd ent)
       (print)
       (if (= (type entx) 'ENAME)
	 (if (wcmatch (cdr (assoc 0 (entget entx))) "INSERT")
	   (vla-Regen (vla-get-ActiveDocument (vlax-get-acad-object)) acAllViewports)
	   )
	 )
       )
     )
    (t
     (if (= flag 1)
       (mk_insert block pt layer scale rotation attribute dynamic)
       (mk_text str pt layer style height width rotation justify)
       )
     )
    )
  )

;MAKE INSERT
(defun mk_insert (block pt layer scale rotation attribute dynamic / acdoc acspc itm lst obj)
  (if (and (tblsearch "BLOCK" block) pt)
    (progn
      (setq acdoc (vla-get-ActiveDocument (vlax-get-acad-object)))
      (setq acspc (vlax-get-property acdoc (if (= (getvar "CVPORT") 1) 'paperspace 'modelspace)))
      (setq obj (vla-InsertBlock acspc (vlax-3d-point pt) block scale scale scale rotation))
      (vlax-put-property obj 'layer layer)
      (foreach att (vlax-invoke obj 'getattributes)
	(if (setq itm (assoc (vla-get-tagstring att) attribute))
	  (vla-put-textstring att (cdr itm))
	  )
	)
      (setq dynlst (mapcar '(lambda (lst) (cons (strcase (car lst)) (cdr lst))) dynlst))
      (foreach dyn (vlax-invoke obj 'getdynamicblockproperties)
	(if (setq itm (assoc (strcase (vla-get-propertyname dyn)) dynamic))
	  (vla-put-value dyn (vlax-make-variant (cdr itm) (vlax-variant-type (vla-get-value dyn))))
	  )
	)
      (vlax-vla-object->ename obj)
      )
    )
  )

;---------- TAO DOI TUONG ----------;

;-----

;---------- ATTRIBUTE ----------;

;ATT GET (LIST)
(defun att_get (ent)
    (mapcar '(lambda (att) (cons (vla-get-tagstring att) (vla-get-textstring att)))
	    (vlax-invoke (vlax-ename->vla-object ent) 'getattributes)
	    )
  )

;ATT SET (TAG)
(defun att_set (ent tag val)
  (setq tag (strcase tag))
  (vl-some
    '(lambda (att)
       (if (= tag (strcase (vla-get-tagstring att)))
	 (progn (vla-put-textstring att val) val)
	 )
       )
    (vlax-invoke (vlax-ename->vla-object ent) 'getattributes)
    )
  )

;---------- ATTRIBUTE ----------;

;-----

;---------- NHAP LIEU ----------;

;CHON DOI TUONG
(defun ent_pick (typ promp / ent)
  (while (not ent)
    (while (not (setq ent (car (entsel (strcat "\n" promp))))))
    (if (not (wcmatch (cdr (assoc 0 (entget ent))) typ)) (setq ent nil))
    )
  ent
  )

;---------- NHAP LIEU ----------;

;-----

;---------- HAM KHAC ----------;

;TABLE LIST
(defun tbl_lst (name / e lst)
  (while (setq e (tblnext name (null e))) (setq lst (cons (cdr (assoc 2 e)) lst)))
  (setq lst (vl-sort (vl-remove-if '(lambda (e) (or (= e "") (member 42 (vl-string->list e)) (member 124 (vl-string->list e)))) lst) '<))
  )

;BOUNDING BOX
(defun boundingbox (ent / a b lst lst1)
  (if
    (and
      (vlax-method-applicable-p (vlax-ename->vla-object ent) 'getboundingbox)
      (not (vl-catch-all-error-p (vl-catch-all-apply 'vla-getboundingbox (list (vlax-ename->vla-object ent) 'a 'b))))
      (setq lst (mapcar 'vlax-safearray->list (list a b)))
      )
    (setq lst1 (mapcar '(lambda ( a ) (mapcar '(lambda ( b ) ((eval b) lst)) a))
		       '((caar cadar) (caadr cadar) (caadr cadadr) (caar cadadr))
		       )
	  lst1 (append (list (list (/ (+ (car (car lst1)) (car (caddr lst1))) 2.) (/ (+ (cadr (car lst1)) (cadr (caddr lst1))) 2.))) lst1)
	  )
    )
  )

;CONVERT NUMBER TO STRING W/ COMMA
(defun rtoc (n p / d l)
  (defun foo (l n)
    (if	(or (not (cadr l)) (= 46 (cadr l)))
      l
      (if (zerop (rem n 3))
	(vl-list* (car l) 44 (foo (cdr l) (1+ n)))
	(cons (car l) (foo (cdr l) (1+ n)))
      )
    )
  )
  (setq d (getvar 'dimzin))
  (setvar 'dimzin 0)
  (setq l (vl-string->list (rtos (abs n) 2 p)))
  (setvar 'dimzin d)
  (vl-list->string
    (append (if (minusp n)
	      '(45)
	      )
	    (foo l (- 3 (rem (fix (/ (log (abs n)) (log 10))) 3)))
	    )
    )
  )

;CONVERT STRING W/ COMMA TO NUMBER
(defun atofc (str mode)
  (if str
    (progn
      (if (or (= mode ".") (= mode ","))
	(while (vl-string-search mode str)
	  (setq str (vl-string-subst "" mode str))
	  )
	)
      (atof str)
      )
    )
  )