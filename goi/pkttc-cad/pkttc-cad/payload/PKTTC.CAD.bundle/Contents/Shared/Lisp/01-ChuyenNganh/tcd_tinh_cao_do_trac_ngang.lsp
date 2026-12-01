(setq 3DUY-ALERT
       (strcat
	 "LISP Tính cao \\U+0111\\U+1ED9 tr\\U+1EAFc ngang v1.01"
	 "\nTác gi\\U+1EA3: 3Duy | Phone: 0922161194"
	 "\nEmail: 3Duy3Duy@gmail.com"
	 "\nTên l\\U+1EC7nh:"
	 "\n     TCS - Thi\\U+1EBFt l\\U+1EADp"
	 "\n     TCD - Tính cao \\U+0111\\U+1ED9"
	 "\n     CNCD - C\\U+1EADp nh\\U+1EADt cao \\U+0111\\U+1ED9"
	 "\n     HELP_TCD - Hi\\U+1EC3n th\\U+1ECB b\\U+1EA3ng tên l\\U+1EC7nh"
	 )
      )

(princ (strcat "\n" 3DUY-ALERT))
(defun C:HELP_TCD () (princ (strcat "\n" 3DUY-ALERT)) (alert 3DUY-ALERT) (princ))
(vl-load-com)

;Khoi tao bien
(defun ND:TCDTN_setvar ()
  (setq 3DUY-TCDTN-SYM
	 '(
	   (3DUY-TCDTN-LAYER . 0)	;Khong duoc sua
	   (3DUY-TCDTN-TXTSTY . 0)	;Khong duoc sua
	   (3DUY-TCDTN-TXTHEI . 0.4)	;Chieu cao chu
	   (3DUY-TCDTN-TXTWID . 0.7)	;Be rong chu
	   (3DUY-TCDTN-TLD . 1)		;Ty le dung chu
	   (3DUY-TCDTN-PREC . 2)	;Phan thap phan
	   (3DUY-TCDTN-MTX . 1.4)	;Chieu dai mui ten
	   (3DUY-TCDTN-MTY . 0.4)	;Chieu cao mui ten
	   (3DUY-TCDTN-PLUS . 0)	;Them dau + dang truoc (0-tat 1-bat)
	   )
	)
  (mapcar '(lambda (lst) (if (not (eval (car lst))) (set (car lst) (cdr lst)))) 3DUY-TCDTN-SYM)
  (or 3DUY-TCDTN-LAYER-NAME (setq 3DUY-TCDTN-LAYER-NAME "3DUY-CDTRACNGANG"));Layer
  (or 3DUY-TCDTN-TXTSTY-NAME (setq 3DUY-TCDTN-TXTSTY-NAME "VN_TCVN"));Style
  (princ)
  )
(ND:TCDTN_setvar)

;Tinh cao do trac ngang
(defun C:tcd ( / ANG ANG1 CAOCHU DY1 DY2 ENT0 ENT1 ENT2 ENT3 FLIPX FLIPY INPUT LAYER LST_ATT MTX MTY OBJ P0 P0H P1 P2 P3 P4 P5 P6 PTX PT_GOC RESULT RONGCHU STR TAG TEMP THAPPHAN TLD TXTSTYLE VALUE)
  (pk:begin "TCD" '("CMDECHO" "DIMZIN") T nil)
  (setvar "CMDECHO" 0)
  (setvar "DIMZIN" 0)
  (or (tblsearch "LAYER" 3DUY-TCDTN-LAYER-NAME) (ND:mk_layer 3DUY-TCDTN-LAYER-NAME 2))
  (setq layer 3DUY-TCDTN-LAYER-NAME)
  (setq txtstyle (if (tblsearch "STYLE" 3DUY-TCDTN-TXTSTY-NAME) 3DUY-TCDTN-TXTSTY-NAME (getvar "TEXTSTYLE")))
  (setq caochu 3DUY-TCDTN-TXTHEI)
  (setq rongchu 3DUY-TCDTN-TXTWID)
  (setq tld 3DUY-TCDTN-TLD)
  (setq thapphan (fix 3DUY-TCDTN-PREC))
  (setq mtx 3DUY-TCDTN-MTX)
  (setq mty 3DUY-TCDTN-MTY)
  (or 3DUY-TCDTN-INPUT (setq 3DUY-TCDTN-INPUT "Nhapcaodo"))
  (or 3DUY-TCDTN-ELE (setq 3DUY-TCDTN-ELE 0.))
  (if
    (and
      (setq pt_goc (getpoint "\nCh\\U+1ECDn \\U+0111i\\U+1EC3m g\\U+1ED1c: "))
      (progn
	(setq input 3DUY-TCDTN-INPUT)
	(while (and (= (type input) 'str) (wcmatch (strcase input) "P*,N*,B*"))
	  (setq temp input)
	  (cond
	    ((wcmatch (strcase input) "P*")
	     (initget "Nhapcaodo Block")
	     (setq input (nentsel "\nCh\\U+1ECDn text cao \\U+0111\\U+1ED9 ho\\U+1EB7c [Nhapcaodo/Block]: "))
	     (and (= (type input) 'list)
		  (assoc 1 (entget (car input)))
		  (setq input (atof (cdr (assoc 1 (entget (car input))))))
		  )
	     )
	    ((wcmatch (strcase input) "N*")
	     (initget "Pickchon Block")
	     (setq input (getreal (strcat "\nNh\\U+1EADp cao \\U+0111\\U+1ED9 ho\\U+1EB7c [Pickchon/Block]" " <" (rtos 3DUY-TCDTN-ELE 2 thapphan) ">: ")))
	     (cond
	       ((numberp input) (setq 3DUY-TCDTN-ELE input))
	       ((not input) (setq input 3DUY-TCDTN-ELE))
	       (t nil)
	       )
	     )
	    ((wcmatch (strcase input) "B*")
	     (initget "Pickchon Nhapcaodo")
	     (setq input (entsel "\nCh\\U+1ECDn Block Att ho\\U+1EB7c [Pickchon/Nhapcaodo]: "))
	     (if (and (= (type input) 'list) (setq lst_att (ND:att_get (car input))))
	       (progn
		 (setq 3DUY-TCDTN-TAG
			(if (> (length lst_att) 1)
			  (setq tag (ND:get_key (mapcar 'car lst_att) 3DUY-TCDTN-TAG "\nCh\\U+1ECDn Tag"))
			  (setq tag (caar lst_att))
			  ))
		 (setq ent0 (car input))
		 (setq input (atof (cdr (assoc tag lst_att))))
		 )
	       )
	     )
	    (t nil)
	    )
	  )
	(setq value input 3DUY-TCDTN-INPUT temp)
	value
	)
      )
    (progn
      ;; Undo and error managed by pk:begin
      (or (tblsearch "LAYER" layer) (setq layer (getvar "CLAYER")))
      (or (tblsearch "STYLE" txtstyle) (setq txtstyle (getvar "TEXTSTYLE")))
      (while (setq p0 (getpoint "\nCh\\U+1ECDn \\U+0111i\\U+1EC3m c\\U+1EA7n tính cao \\U+0111\\U+1ED9: "))
	(if (/= 3DUY-TCDTN-INPUT "Block")
	  (progn
	    (if (not (setq p0h (getpoint "\nCh\\U+1ECDn h\\U+01B0\\U+1EDBng: " p0))) (setq p0h (car (cdr (grread t)))) t)
	    (setq ang (angle p0 p0h))
	    (setq result (+ value (/ (- (cadr p0) (cadr pt_goc)) tld)))
	    (setq str (rtos result 2 thapphan))
	    (if (and (>= result 0) (= 3DUY-TCDTN-PLUS 1)) (setq str (strcat "+" str)))
	    (cond
	      ((and (>= ang 0) (< ang (* pi 0.5))) (setq flipX 1 flipY 1))
	      ((and (>= ang (* pi 0.5)) (< ang pi)) (setq flipX -1 flipY 1))
	      ((and (>= ang pi) (< ang (* pi 1.5))) (setq flipX -1 flipY -1))
	      (t (setq flipX 1 flipY -1))
	      )
	    (setq p0 (trans p0 1 0))
	    (setq dy1 (min (* mty 0.5) (* caochu 0.5)))
	    (if (< (setq dy2 (* mty flipY)) 0)
	      (setq dy2 (min dy2 (* caochu -1.5)))
	      )
	    (setq p1 (ND:tt p0 (* caochu -0.5) 0))
	    (setq p2 (ND:tt p0 (* caochu 0.5) 0))
	    (setq p3 (ND:tt p0 (* dy1 0.5 flipX) (* dy1 flipY)))
	    (setq p4 (ND:tt p0 (* dy1 -0.5 flipX) (* dy1 flipY)))
	    (setq p5 (ND:tt p0 0 dy2))
	    (setq p6 (ND:tt p0 (* mtx flipX) dy2))
	    (setq ptx (ND:tt p0 (* mtx 0.5 flipX) (+ dy2 (* caochu 0.75))))
	    (setq ent1 (ND:mk_line p1 p2 layer))
	    (setq ent2 (ND:mk_pline (list p3 p4 p0 p5 p6) layer))
	    (setq ent3 (ND:mk_text str ptx layer txtstyle caochu rongchu 0 acAlignmentMiddleCenter nil))
	    (setq ang1 (angle '(0 0) (getvar 'ucsxdir)))
	    (vla-Rotate (vlax-ename->vla-object ent1) (vlax-3d-point p0) ang1)
	    (vla-Rotate (vlax-ename->vla-object ent2) (vlax-3d-point p0) ang1)
	    (vla-Rotate (vlax-ename->vla-object ent3) (vlax-3d-point p0) ang1)
	    )
	  (progn
	    (setq result (+ value (/ (- (cadr p0) (cadr pt_goc)) tld)))
	    (setq str (rtos result 2 thapphan))
	    (if (and (>= result 0) (= 3DUY-TCDTN-PLUS 1)) (setq str (strcat "+" str)))
	    (setq obj (vla-Copy (vlax-ename->vla-object ent0)))
	    (vla-Move obj (vlax-3d-point (ND:ins_pt ent0)) (vlax-3d-point (trans p0 1 0)))
	    (ND:att_set (vlax-vla-object->ename obj) tag str)
	    )
	  )
	)
      )
    )
  (pk:end)
  (princ)
  )

;Mo hop thoai DCL
(defun C:tcs ( / DCH DCL DIALOG TITLE)
  (pk:begin "TCS" '("CMDECHO" "DIMZIN") nil nil)
  (setvar "CMDECHO" 0)
  (setvar "DIMZIN" 0)
  (setq title "Tính cao \\U+0111\\U+1ED9 tr\\U+1EAFc ngang v1.01")
  (setq dialog "TCDTN")
  (setq dcl (vl-filename-mktemp nil nil ".dcl"))
  (cond
    ((not (ND:TCDTN_dcl dcl dialog title))
     (princ "\nDCL file could not be written.")
     )
    ((<= (setq dch (load_dialog dcl)) 0)
     (princ "\nDCL file could not be loaded.")
     )
    ((not (new_dialog dialog dch))
     (princ "\nProgram dialog could not be loaded.")
     )
    (t
     (ND:TCDTN_settile)
     (action_tile "accept" "(ND:TCDTN_savevar)")
     (action_tile "cancel" "(done_dialog)")
     (start_dialog)
     (pk:register-dcl dch dcl)
     (unload_dialog dch)
     )
    )
  (pk:end)
  (princ)
  )

;Tu dong dien theo bien
(defun ND:TCDTN_settile ( / lst)
  (or (tblsearch "LAYER" 3DUY-TCDTN-LAYER-NAME) (ND:mk_layer 3DUY-TCDTN-LAYER-NAME 2))
  (setq lst (ND:table_lst "LAYER"))
  (start_list "3DUY-TCDTN-LAYER" 3)
  (mapcar 'add_list lst)
  (end_list)
  (if (member 3DUY-TCDTN-LAYER-NAME lst)
    (setq 3DUY-TCDTN-LAYER (vl-position 3DUY-TCDTN-LAYER-NAME lst))
    )
  
  (setq lst (ND:table_lst "STYLE"))
  (start_list "3DUY-TCDTN-TXTSTY" 3)
  (mapcar 'add_list lst)
  (end_list)
  (if (member 3DUY-TCDTN-TXTSTY-NAME lst)
    (setq 3DUY-TCDTN-TXTSTY (vl-position 3DUY-TCDTN-TXTSTY-NAME lst))
    )
  
  (mapcar '(lambda (sym) (set_tile (vl-symbol-name sym) (vl-string-right-trim "." (vl-string-right-trim "0" (rtos (eval sym) 2 8))))) (mapcar 'car 3DUY-TCDTN-SYM))
  )

;Luu gia tri dien vao bien
(defun ND:TCDTN_savevar ()
  (cond
    ((<= (atof (get_tile "3DUY-TCDTN-TXTHEI")) 0) (alert "Nh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TCDTN-TXTHEI" 2))
    ((<= (atof (get_tile "3DUY-TCDTN-TXTWID")) 0) (alert "Nh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TCDTN-TXTWID" 2))
    ((<= (atof (get_tile "3DUY-TCDTN-TLD")) 0) (alert "Nh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TCDTN-TLD" 2))
    ((< (atof (get_tile "3DUY-TCDTN-PREC")) 0) (alert "Nh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TCDTN-PREC" 2))
    ((<= (atof (get_tile "3DUY-TCDTN-MTX")) 0) (alert "Nh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TCDTN-MTX" 2))
    ((<= (atof (get_tile "3DUY-TCDTN-MTY")) 0) (alert "Nh\\U+1EADp l\\U+1EA1i !") (mode_tile "3DUY-TCDTN-MTY" 2))
    (t
     (mapcar '(lambda (sym) (set sym (atof (get_tile (vl-symbol-name sym))))) (mapcar 'car 3DUY-TCDTN-SYM))
     (setq 3DUY-TCDTN-LAYER-NAME (nth (fix 3DUY-TCDTN-LAYER) (ND:table_lst "LAYER")))
     (setq 3DUY-TCDTN-TXTSTY-NAME (nth (fix 3DUY-TCDTN-TXTSTY) (ND:table_lst "STYLE")))
     (done_dialog)
     )
    )
  )

;Tao file DCL
(defun ND:TCDTN_dcl (dcl dialog title / des lst)
  (setq des (open dcl "w"))
  (setq lst
	 (list
	   dialog
	   ": dialog"
	   "	{"
	   (strcat "\tlabel = \"" title "\";")
	   "	: column"
	   "		{"
	   "		: boxed_column"
	   "			{"
	   "			label = \"Thi\\U+1EBFt l\\U+1EADp\";"
	   "			: popup_list { key = \"3DUY-TCDTN-LAYER\"; label = \"Layer\"; edit_width = 26.5; }"
	   "			: popup_list { key = \"3DUY-TCDTN-TXTSTY\"; label = \"Style\"; edit_width = 26.5; }"
	   "			: row"
	   "				{"
	   "				: column"
	   "					{"
	   "					: edit_box { key = \"3DUY-TCDTN-TXTHEI\"; label = \"Cao ch\\U+1EEF\"; edit_width = 6; }"
	   "					: edit_box { key = \"3DUY-TCDTN-TLD\"; label = \"T\\U+1EF7 l\\U+1EC7 \\U+0111\\U+1EE9ng 1/\"; edit_width = 6; }"
	   "					: edit_box { key = \"3DUY-TCDTN-MTX\"; label = \"Ch.dài m\\U+0169i tên\"; edit_width = 6; }"
	   "					}"
	   "				: column"
	   "					{"
	   "					: edit_box { key = \"3DUY-TCDTN-TXTWID\"; label = \"R\\U+1ED9ng ch\\U+1EEF\"; edit_width = 6; }"
	   "					: edit_box { key = \"3DUY-TCDTN-PREC\"; label = \"S\\U+1ED1 th\\U+1EADp phân\"; edit_width = 6; }"
	   "					: edit_box { key = \"3DUY-TCDTN-MTY\"; label = \"Ch.cao m\\U+0169i tên\"; edit_width = 6; }"
	   "					}"
	   "				}"
	   "			: toggle { key = \"3DUY-TCDTN-PLUS\"; label = \"Thêm d\\U+1EA5u ''+'' phía tr\\U+01B0\\U+1EDBc\"; }"
	   "			}"
	   "		: boxed_column"
	   "			{"
	   "			label = \"Tác gi\\U+1EA3\";"
	   "			: text { key = \"3DUY-TACGIA\"; value = \"3Duy  |  0922161194  |  3Duy3Duy@gmail.com\" ; }"
	   "			}"
	   "		ok_cancel;"
	   "		}"
	   "	}"
	   ))
  (foreach x lst (write-line x des))
  (setq des (close des))
  (while (not (findfile dcl)))
  dcl
  )

;Cap nhat cao do trac ngang
(defun C:cncd ( / DIS1 DIS2 E2 ELST ELST_INS ELST_PL ELST_TXT ENT0 FILTER INPUT LAYER LST LST_ATT LST_BLK-TAG LST_PT P0 P1 P2 PT_GOC RESULT STR TAG TEMP THAPPHAN TLD TMP VALUE)
  (pk:begin "CNCD" '("CMDECHO" "DIMZIN") T nil)
  (setvar "CMDECHO" 0)
  (setvar "DIMZIN" 0)
  (setq layer 3DUY-TCDTN-LAYER-NAME)
  (setq tld 3DUY-TCDTN-TLD)
  (setq thapphan (fix 3DUY-TCDTN-PREC))
  (or 3DUY-TCDTN-INPUT (setq 3DUY-TCDTN-INPUT "Nhapcaodo"))
  (or 3DUY-TCDTN-ELE (setq 3DUY-TCDTN-ELE 0.))
  (if
    (and
      (setq pt_goc (getpoint "\nCh\\U+1ECDn \\U+0111i\\U+1EC3m g\\U+1ED1c: "))
      (progn
	(setq input 3DUY-TCDTN-INPUT)
	(while (and (= (type input) 'str) (wcmatch (strcase input) "P*,N*,B*"))
	  (setq temp input)
	  (cond
	    ((wcmatch (strcase input) "P*")
	     (initget "Nhapcaodo Block")
	     (setq input (nentsel "\nCh\\U+1ECDn text cao \\U+0111\\U+1ED9 ho\\U+1EB7c [Nhapcaodo/Block]: "))
	     (and (= (type input) 'list)
		  (assoc 1 (entget (car input)))
		  (setq input (atof (cdr (assoc 1 (entget (car input))))))
		  )
	     )
	    ((wcmatch (strcase input) "N*")
	     (initget "Pickchon Block")
	     (setq input (getreal (strcat "\nNh\\U+1EADp cao \\U+0111\\U+1ED9 ho\\U+1EB7c [Pickchon/Block]" " <" (rtos 3DUY-TCDTN-ELE 2 thapphan) ">: ")))
	     (cond
	       ((numberp input) (setq 3DUY-TCDTN-ELE input))
	       ((not input) (setq input 3DUY-TCDTN-ELE))
	       (t nil)
	       )
	     )
	    ((wcmatch (strcase input) "B*")
	     (initget "Pickchon Nhapcaodo")
	     (setq input (entsel "\nCh\\U+1ECDn Block Att ho\\U+1EB7c [Pickchon/Nhapcaodo]: "))
	     (if (and (= (type input) 'list) (setq lst_att (ND:att_get (car input))))
	       (progn
		 (setq 3DUY-TCDTN-TAG
			(if (> (length lst_att) 1)
			  (setq tag (ND:get_key (mapcar 'car lst_att) 3DUY-TCDTN-TAG "\nCh\\U+1ECDn Tag"))
			  (setq tag (caar lst_att))
			  ))
		 (setq ent0 (car input))
		 (setq input (atof (cdr (assoc tag lst_att))))
		 )
	       )
	     )
	    (t nil)
	    )
	  )
	(setq value input 3DUY-TCDTN-INPUT temp)
	value
	)
      (princ "\nCh\\U+1ECDn nhóm \\U+0111\\U+1ED1i t\\U+01B0\\U+1EE3ng mu\\U+1ED1n c\\U+1EADp nh\\U+1EADt cao \\U+0111\\U+1ED9: ")
      (setq filter (list
		 (cons -4 "<OR")
		 (cons 0 "INSERT")
		 (cons -4 "<AND") (cons 0 "*TEXT,*POLYLINE") (cons 8 layer) (cons -4 "AND>")
		 (cons -4 "OR>")
		 ))
      (setq elst (vl-remove-if 'listp (mapcar 'cadr (if (ssget filter) (ssnamex (ssget "_P"))))))
      )
    (progn
      ;; Undo managed by pk:begin
      (if (setq elst_ins (vl-remove-if-not 'ND:att_get elst))
	(setq lst_blk-tag (ND:att_pick_all elst_ins))
	)
      (foreach ent (setq elst_ins (vl-remove-if-not 'ND:att_get elst))
	(setq p0 (ND:ins_pt ent))
	(setq result (+ value (/ (- (cadr p0) (cadr pt_goc)) tld)))
	(setq str (rtos result 2 thapphan))
	(if (and (>= result 0) (= 3DUY-TCDTN-PLUS 1)) (setq str (strcat "+" str)))
	(ND:att_set ent (cdr (assoc (ND:get_blkname ent) lst_blk-tag)) str)
	)
      (if (and (setq elst_txt (vl-remove-if-not '(lambda (ent) (wcmatch (cdr (assoc 0 (entget ent))) "*TEXT")) elst))
	       (setq elst_pl (vl-remove-if-not '(lambda (ent) (wcmatch (cdr (assoc 0 (entget ent))) "*POLYLINE")) elst))
	       )
	(foreach e1 elst_txt
	  (setq p0 nil)
	  (setq p1 (ND:ins_pt e1))
	  (setq tmp elst_pl)
	  (while tmp
	    (setq e2 (car tmp))
	    (setq lst_pt (ND:get_vertex e2))
	    (setq p2 (ND:midpoint (nth 3 lst_pt) (nth 4 lst_pt)))
	    (setq dis2 (distance p1 p2))
	    (if (or
		  (not p0)
		  (and (< dis2 dis1) (> (cadr p1) (cadr p2)))
		  )
	      (setq dis1 dis2 p0 (nth 2 lst_pt))
	      )
	    (setq tmp (cdr tmp))
	    )
	  (if p0
	    (progn
	      (setq result (+ value (/ (- (cadr p0) (cadr pt_goc)) tld)))
	      (setq str (rtos result 2 thapphan))
	      (if (and (>= result 0) (= 3DUY-TCDTN-PLUS 1)) (setq str (strcat "+" str)))
	      (setq lst (entget e1))
	      (entmod (subst (cons 1 str) (assoc 1 lst) lst))
	      )
	    )
	  )
	)
      )
    )
  (pk:end)
  (princ)
  )

;--------------------------------------------------
;--------------------------------------------------
;--------------------------------------------------
;--------------------------------------------------
;--------------------------------------------------
;------------------SUB FUNCTION--------------------
;--------------------------------------------------
;--------------------------------------------------
;--------------------------------------------------
;--------------------------------------------------
;--------------------------------------------------

;--------------------------------
;---------- TABLE LIST ----------
;--------------------------------

;Table list
(defun ND:table_lst (name / e lst)
  (while (setq e (tblnext name (null e))) (setq lst (cons (cdr (assoc 2 e)) lst)))
  (setq lst (vl-sort (vl-remove-if '(lambda (e) (or (= e "") (member 42 (vl-string->list e)) (member 124 (vl-string->list e)))) lst) '<))
  )

;-----------------------------------
;---------- TAO DOI TUONG ----------
;-----------------------------------

;ENTMK-Layer
(defun ND:mk_layer (name addlst / lst)
  (setq lst
	 (append
	   (list
	     (cons 0 "LAYER")
	     (cons 100 "AcDbSymbolTableRecord")
	     (cons 100 "AcDbLayerTableRecord")
	     (cons 2 name)
	     (cons 6 "Continuous")
	     (cons 62 7)
	     (cons 70 0)
	     (cons 290 1)
	     (cons 370 -3)
	     )
	   (if (= (type addlst) 'int) (list (cons 62 addlst)) addlst)
	   ))
  (if (tblsearch "LAYER" name)
    (entmod (cons (cons -1 (tblobjname "LAYER" name)) lst))
    (entmakex lst)
    )
  name
  )

;ENTMK-Pline
(defun ND:mk_pline (lst_pt addlst / pt)
  (entmakex
    (append
      (list
	(cons 0 "LWPOLYLINE")
	(cons 100 "AcDbEntity")
	(cons 100 "AcDbPolyline")
	(cons 90 (length lst_pt))
	)
      (mapcar '(lambda (pt) (cons 10 pt)) lst_pt)
      (cond
	((= (type addlst) 'list) addlst)
	((= (type addlst) 'str) (list (cons 8 addlst)))
	((= (type addlst) 'int) (list (cons 62 addlst)))
	(t nil)
	)
      ))
  )

;ENTMK-Line
(defun ND:mk_line (pt1 pt2 addlst)
  (entmakex
    (append
      (list
	(cons 0 "LINE")
	(cons 10 pt1)
	(cons 11 pt2)
	)
      (cond
	((= (type addlst) 'list) addlst)
	((= (type addlst) 'str) (list (cons 8 addlst)))
	((= (type addlst) 'int) (list (cons 62 addlst)))
	(t nil)
	)
      ))
  )

;ENTMK-Text
(defun ND:mk_text (str pt layer style height width rotation justify addlst / ent obj)
  (setq ent
	 (entmakex
	   (append
	     (list
	       (cons 0 "TEXT")
	       (cons 100 "AcDbEntity")
	       (cons 100 "AcDbText")
	       (cons 1 str)
	       (cons 7 style)
	       (cons 8 layer)
	       (cons 10 pt)
	       (cons 11 pt)
	       (cons 40 height)
	       (cons 41 width)
	       (cons 50 rotation)
	       )
	     (if (= (type addlst) 'list) addlst)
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

;--------------------------------
;---------- ATTRIBUTTE ----------
;--------------------------------

;Thong ke Att.Val theo Insert
(defun ND:att_get (ent / enx)
  (if (and (setq ent (entnext ent)) (= "ATTRIB" (cdr (assoc 0 (setq enx (entget ent))))))
    (cons (cons (cdr (assoc 2 enx)) (cdr (assoc 1 (reverse enx)))) (ND:att_get ent))
    )
  )

;Set Att (1 Tag) theo Insert
(defun ND:att_set (ent tag val)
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

;Att pick (elst)
;SUB FUNC: ND:get_blkname, ND:att_get, ND:get_key
(defun ND:att_pick_all (elst / lst lst_name name)
  (foreach ent elst
    (if (not (assoc (setq name (ND:get_blkname ent)) lst_name))
      (progn
	(setq lst (mapcar 'car (ND:att_get ent)))
	(if (> (length lst) 1)
	  (setq lst (cons name (ND:get_key lst (car lst) name)))
	  (setq lst (cons name (car lst)))
	  )
	(if lst (setq lst_name (cons lst lst_name)))
	)
      )
    )
  lst_name
  )

;-------------------------------------
;---------- XU LY DOI TUONG ----------
;-------------------------------------

;Lay ten Block (co dau tieng Viet)
(defun ND:get_blkname (ent / lst name)
  (vl-catch-all-apply '(lambda ()
			 (setq lst (entget (cdr (assoc 340 (entget (vlax-vla-object->ename (vla-item (vla-item (vla-GetExtensionDictionary (vlax-ename->vla-object ent)) "AcDbBlockRepresentation") "AcDbRepData")))))))
			 ))
  (if (not lst) (setq lst (entget ent)))
  (setq name (cdr (assoc 2 lst)))
  )

;Lay diem chen (diem can le text) doi tuong
(defun ND:ins_pt (ent / lst pt)
  (if (= (type ent) 'ename)
    (progn
      (setq lst (entget ent))
      (setq pt (cdr (assoc 11 lst)))
      (if (or
	    (not pt)
	    (equal (list (car pt) (cadr pt)) '(0 0))
	    (equal (list (car pt) (cadr pt)) '(1 0))
	    )
	(cdr (assoc 10 lst))
	pt
	)
      )
    )
  )

;Trung diem 2D
(defun ND:midpoint (pt1 pt2)
  (list (/ (+ (car pt1) (car pt2)) 2.) (/ (+ (cadr pt1) (cadr pt2)) 2.))
  )

;Tinh tien 2D
(defun ND:tt (pt dtx dty)
  (list (+ (car pt) dtx) (+ (cadr pt) dty))
  )

;-------------------------------
;---------- NHAP LIEU ----------
;-------------------------------

;Nhap Keyword
(defun ND:get_key (key default promp / del init key_init key_select result select str)
  (setq key_init key)
  (foreach del (list " " "_")
    (setq key_init (mapcar '(lambda (str) (while (vl-string-search del str) (setq str (vl-string-subst "" del str))) str) key_init))
    )
  (setq key_select (mapcar '(lambda (str) (while (vl-string-search "_" str) (setq str (vl-string-subst "" "_" str))) str) key))
  (setq init (strcat (car key_init) (apply 'strcat (mapcar (function (lambda (x) (strcat " " x))) (cdr key_init)))))
  (setq select (strcat (car key_select) (apply 'strcat (mapcar (function (lambda (x) (strcat "/" x))) (cdr key_select)))))
  (if (member default key) (setq default (nth (vl-position default key) key_select)) (setq default (car key_select)))
  (initget init)
  (setq promp (strcat "\n" promp " [" select "] <" default ">: "))
  (if (setq result (getkword promp))
    (nth (vl-position result key_init) key)
    (nth (vl-position default key_select) key)
    )
  )

;------------------------------
;---------- HAM KHAC ----------
;------------------------------

;Get vertex
(defun ND:get_vertex (ent / i lst)
  (if (wcmatch (cdr (assoc 0 (entget ent))) "ARC,LINE")
    (setq lst (list (vlax-curve-getPointAtDist ent 0)
		    (vlax-curve-getPointAtParam ent (vlax-curve-getEndParam ent))
		    ))
    (repeat (setq i (1+ (fix (vlax-curve-getEndParam ent))))
      (setq lst (cons (vlax-curve-getPointAtParam ent (setq i (1- i))) lst))
      )
    )
  )