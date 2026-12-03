;(princ    "\n Neu bi loi Automation dung lenh xoatenmayinreg sua loi nhe"  )
(defun c:inn (/ sd dsmayin chonmayin udindex dskhogiay dsplotstyle MyPrinter ddiag dcl_id
				tenmayin pIndex tenkhogiay  gIndex tenplotstyle psIndex tenblk fn fname
			 )
  (pk:begin "INN" '("CMDECHO" "CTAB" "BACKGROUNDPLOT") T T)
  (setenv "BACKGROUNDPLOT" "0")
  (setq OldEcho (getvar "cmdecho"))
  (setvar "cmdecho" 0)
  (pk:ucs-world)
  ;----------tao file dcl
  ;(create_dialog_INN)
  ;----------kiem tra & tao regedit
  (registry)
  ;--------- tao danh sach them vao dcl
  (setq dsmayin (PrintersList))
  (setq dsplotstyle (PlotStyle))
  ;--- load dcl
  (setq ddiag 6)
  (while (>= ddiag 5)	;de cho dcl hien sau khi pick (sau cac action_tile)
	  (create_dialog_INN)
      (setq dcl_id (load_dialog fname))
      (if	(not (new_dialog "INN" dcl_id))
          (progn
	     (alert "The INN.DCL file could not be loaded!")
	     (exit)
          )
      );if
      ;-------------------gan thong tin vao tenmayin
      (start_list "tenmayin" 3)	;; tao list moi hoan toan
      (mapcar 'add_list dsmayin)
      (end_list)
      (if	(/= (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenmayin") nil)
		(progn
			(setq tenmayin (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenmayin"))
			(set_tile "tenmayin" (itoa (cond ((vl-position tenmayin dsmayin)) (0))));Set lai nhu lan truoc (may in da luu khong con trong danh sach thi chon muc dau, khong bao loi)
		)
      )
      ;-------------------; update lai ten kho giay cho phu hop voi may in
      (updatekhogiay)
      ;------------------- gan thong tin vao plotstyle
      (start_list "plotstyle" 3)
      (mapcar 'add_list dsplotstyle)
      (end_list)
      (if	(/= (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenplotstyle") nil)
		(progn
           (setq tenplotstyle (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenplotstyle"))
		   (set_tile	"plotstyle" (itoa (cond ((vl-position tenplotstyle dsplotstyle)) (0)))) ;set lai nhu lan truoc (bang net da luu khong con thi chon muc dau)
		)
      )
      ;kiem tra gia tri truoc do dc luu chua
      (if	(and (/= (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenkhogiay")   nil )(/= (vl-position (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenkhogiay") dskhogiay) nil))
		(progn
           (setq tenkhogiay (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenkhogiay"))
		   (set_tile	"khogiay" (itoa (vl-position tenkhogiay dskhogiay))) ;set lai nhu lan truoc
		)
      )
      ;; Lay ten block Title
      (if	(/= (vl-registry-read "HKEY_CURRENT_USER\\INN\\blocktitlename")  nil)
           (progn
			(setq tenblk (vl-registry-read "HKEY_CURRENT_USER\\INN\\blocktitlename"))
	        (set_tile "tenblocktitle" tenblk)
           )
	        (set_tile "tenblocktitle" "")
      );if
      ;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
      ; goi cac ham con khi click chuot vao cac tile
      ;; luu ca 3 gia tri dang hien tren hop thoai truoc khi dong: neu khong, in bang may/kho giay/net in cu trong registry khong khop hop thoai -> "invalid media configuration"
      (action_tile "printfd" "(luutatca)(setq ddiag 3)(done_dialog)")
      (action_tile "editplotstyle" "(suaplotstyle)")
      (action_tile "tenmayin" "(updatekhogiay)(luutatca)")
	  (action_tile "khogiay" "(luutatca)")
	  (action_tile "plotstyle" "(luutatca)")
      (action_tile  "print" "(luutatca)(setq ddiag 1)(done_dialog)")
      (action_tile "preview" "(luutatca)(setq ddiag 4)(done_dialog)")
      (action_tile "cancel" "(setq ddiag 2)(done_dialog)")
      (action_tile "getblock" "(luutatca)(setq ddiag 5)(done_dialog)") ; lay kung ten
      ;;;--- Display the dialog box
      (setq ddiag 2)   ; dong bang dau X/Esc: coi nhu Cancel; nut Pick/Print/... se ghi de ddiag. (done_dialog khong doi so cung tra 0 nen khong the dua vao gia tri start_dialog)
      (setq sd (start_dialog))
      ;;;--- Unload the dialog box
      (unload_dialog dcl_id)
	  ;;;delete the temp DCL file
	  (vl-file-delete fname)
      ;;;--- If the user pressed the PRINT button (neu ddiag >=4 thi vong lap while se quay lai va dcl lai hien len
      (if	(= ddiag 1)
		(inn1)
      )
      ;;;--- If the user pressed the PREVIEW button
      (if	(= ddiag 4)
                (Preview)
      )
      ;;;--- If the user pressed the Cancel button
      (if	(= ddiag 2)
           (princ "\nTPL cancelled!")
      )
      ;;;--- If the user pressed the Help button
         (if	(= ddiag 3)
            (infd)
          )
      (if	(= ddiag 5)
            (getblocktitle)
      )
  );while 4
  ;(done-progn)
  (setvar "cmdecho" OldEcho)
  (pk:end)
  (princ)
);;;;;;;;;;;;;;;Defun
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;----------kiem tra & tao regedit
(defun registry ()
    (if (= (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenmayin") nil )
    	(vl-registry-write "HKEY_CURRENT_USER\\INN\\tenmayin")  )
    (if (= (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenkhogiay") nil )
		(vl-registry-write "HKEY_CURRENT_USER\\INN\\tenkhogiay"))
    (if (= (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenplotstyle") nil )
		(vl-registry-write "HKEY_CURRENT_USER\\INN\\tenplotstyle"))
	(if (= (vl-registry-read "HKEY_CURRENT_USER\\INN\\blocktitlename") nil )
		(vl-registry-write "HKEY_CURRENT_USER\\INN\\blocktitlename"))
)
;---------------------------------------------------------------------------------------------------------------------------
(defun luutatca () (luumayin) (luukhogiay) (luuplotstyle))
(defun luumayin()  ;;; luu gia tri de xu ly
  ;; lay ten may in
  (setq tenmayin (get_tile "tenmayin"))
  (if (/= tenmayin "")
    (progn
      (setq pIndex (atoi tenmayin))
      (setq tenmayin (nth pIndex dsmayin))
    )
  )
  (vl-registry-write "HKEY_CURRENT_USER\\INN\\tenmayin"   ""   tenmayin  )	; luu ten may in
)
;---------------------------------------------------------------------------------------------------------------------------
(defun luukhogiay()  ;;; luu gia tri de xu ly
  ;; lay kho giay  
  (setq tenkhogiay (get_tile "khogiay"))
  (if (/= tenkhogiay "")
    (progn
      (setq gIndex (atoi tenkhogiay))
      (setq tenkhogiay (nth gIndex dskhogiay))
    )
  )
  (vl-registry-write "HKEY_CURRENT_USER\\INN\\tenkhogiay"  ""  tenkhogiay )	;luu ten kho giay 
)
;---------------------------------------------------------------------------------------------------------------------------
(defun luuplotstyle()  ;;; luu gia tri de xu ly
  ;; lay plotstyle
  (setq tenplotstyle (get_tile "plotstyle"))
  (if (/= tenplotstyle "")
    (progn
      (setq psIndex (atoi tenplotstyle))
      (setq tenplotstyle (nth psIndex dsplotstyle))
    )
  )
  (vl-registry-write  "HKEY_CURRENT_USER\\INN\\tenplotstyle"    ""    tenplotstyle ); luu plotstyle  
)
;---- Ham con pick lay ten blocktitle ----------------------------------------------------------------------------
(defun getblocktitle ()
	(setq tenblk (entsel "\nCh\U+1ECDn BLOCK khung t\U+00EAn chu\U+1EA9n: "))
  	(while (or
			(null tenblk)
	   		(/= "INSERT" (cdr (assoc 0 (entget (car tenblk)))))
	 		)
    	(princ "\n\U+0110\U+1ED1i t\U+01B0\U+1EE3ng ch\U+1ECDn kh\U+00F4ng ph\U+1EA3i l\U+00E0 Block! Ch\U+1ECDn l\U+1EA1i: ")
    	(setq tenblk (entsel "\nCh\U+1ECDn BLOCK khung t\U+00EAn chu\U+1EA9n: "))
  	);end while
  	(setq tenblk (cdr (assoc 2 (entget (car tenblk)))))
	(vl-registry-write "HKEY_CURRENT_USER\\INN\\blocktitlename"	""   tenblk )
)
;===========================================================================================================================
;; -plot tra loi san: tab Model KHONG hoi "plot paper space last" va "hide paper space objects" (2 cau it hon tab Layout).
;; Tra thua cau thi dap an du bi AutoCAD hieu la lenh (vd "Unknown command Y") hoac Enter lap lai lenh -plot, gay loi "invalid media configuration".
(defun inn-plot (pt1 pt2 cuoi / lay)
  (setq lay (/= (getvar "CTAB") "Model"))
  (apply 'command
	 (append (list "-plot" "yes" "" tenmayin tenkhogiay "m" "l" "n" "w" pt1 pt2 "f" "c" "y" tenplotstyle "" "")
		 (if lay '("" "") nil)
		 cuoi)))
;; Ham in nhanh tren ban ve hien hanh
;===========================================================================================================================
(defun inn1 (/ pt1 pt2 Rec ssblk lstkhung i lay blkname)
  (setq tenblk (vl-registry-read "HKEY_CURRENT_USER\\INN\\blocktitlename"))
  (setq tenmayin (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenmayin"))
  (setq tenkhogiay (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenkhogiay"))
  (setq tenplotstyle (vl-registry-read "HKEY_CURRENT_USER\\INN\\tenplotstyle"))
  (setq currentLayout (getvar "ctab"))
  (foreach lay (append '("Model") (layoutlist))
    (setvar "CTAB" lay)			; duyet qua cac tab layoutlist de in
    (if (/= (getvar "ctab") "Model")
		(vla-put-MSpace (vla-get-Activedocument (vlax-get-Acad-Object)) :vlax-false)
    ) ;end if
    (setq ssblk	(ssget "x"
		       (list (cons 0 "INSERT")
			     (cons 2 tenblk)
			     (cons 410
				   (if (eq 1 (getvar 'CVPORT))
				     (getvar 'CTAB)
				     "Model"
				   )
			     )
		       )
		)
    )
    (if	(/= ssblk nil)
      (progn
	(setq lstkhung '())
	(setq i 0)
	(while (< i (sslength ssblk))
	  (setq blkname (ssname ssblk i))
	  (setq	Rec (zeobj blkname)
		pt1 (nth 0 Rec);;LL
		pt2 (nth 1 Rec);;UR
	  )
	  (setq lstkhung (cons (list pt1 pt2) lstkhung))
	  (setq i (+ i 1))
	)				;while
;(setq  lstkhung  (reverse  lstkhung))
;---------------- Sort khung Left => Right and Top => Bottom 
	(setq lstkhung
	       (vl-sort	lstkhung
			'(lambda (a b)
;			   (if (= (cadar a) (cadar b))
			   (if (<= ( abs (- (cadar a)  (cadar b))) 100)
			     (< (caar a) (caar b))
			     (> (cadar a) (cadar b))
			   )
			 )
	       )
	)
;-------------------------------------------------------------------------------------
	(setq i 0)
	(while (< i (length lstkhung))
	  (setq pt1 (car (nth i lstkhung)));;LL
	  (setq pt2 (cadr (nth i lstkhung)));;UR
	  (inn-plot pt1 pt2 '("" ""))
	  (command "DELAY" "100"); delay de in cham thoi, in nhanh qua se bi loi
	  (setq i (1+ i))
	)
      );progn
    );if
  ); foreach
  (setvar "CTAB" currentLayout)
  (princ)
)
;defun
;------------------------------------------------
(defun Preview (/ i pt1 pt2 Rec ssblk lstkhung blkname)
  (setq tenblk (vl-registry-read "HKEY_CURRENT_USER\\INN\\blocktitlename"))
  (prompt "\nCh\U+1ECDn khung t\U+00EAn c\U+00E1c b\U+1EA3n v\U+1EBD mu\U+1ED1n xem tr\U+01B0\U+1EDBc ho\U+1EB7c in \U+0111\U+01A1n l\U+1EBB: ")
  (setq ssblk (ssget (list (cons 0 "INSERT") (cons 2 tenblk))))
  (if	(/= ssblk nil)
   (progn
	(setq lstkhung '())
	(setq i 0)
	(while (< i (sslength ssblk))
	  (setq blkname (ssname ssblk i))
	  (setq	Rec (zeobj blkname)
		pt1 (nth 0 Rec);;LL
		pt2 (nth 1 Rec);;UR
	  )
	  (setq lstkhung (cons (list pt1 pt2) lstkhung))
	  (setq i (+ i 1))
	);while
;---------------- Sort khung Left => Right and Top => Bottom 
	(setq lstkhung
	       (vl-sort	lstkhung
			'(lambda (a b)
;			   (if (= (cadar a) (cadar b))
			   (if (<= ( abs (- (cadar a)  (cadar b))) 100)
			     (< (caar a) (caar b))
			     (> (cadar a) (cadar b))
			   )
			 )
	       )
	)
;-------------------------------------------------------------------------------------
	(setq i 0)
	(while (< i (length lstkhung))
	  (setq pt1 (car (nth i lstkhung)));;LL
	  (setq pt2 (cadr (nth i lstkhung)));;UR
	  (inn-plot pt1 pt2 '("y" "y"))
	  (command "DELAY" "100"); delay de in cham thoi, in nhanh qua se bi loi
	  (setq i (1+ i))
	)
   );progn
  );if
);defun
;=========================================================== get Active Layout
(defun ActLay ()		;;;get Active Layout
  (vla-get-ActiveLayout
    (vla-get-activedocument (vlax-get-acad-object))
  )
)
;=========================================================== danh sach may in
(defun PrintersList ()			;;;get Printers List- danh sach may in:STRING
  	(vla-RefreshPlotDeviceInfo (ActLay))
  	(vlax-safearray->list
    		(vlax-variant-value (vla-GetPlotDeviceNames (ActLay)))
  	)
)
;=========================================================== danh sach plotstyle
(defun PlotStyle ()			;;;danh sach style:STRING
  (vla-RefreshPlotDeviceInfo (ActLay))
  (vlax-safearray->list
    (vlax-variant-value (vla-GetPlotStyleTableNames (ActLay)))
  )
)
;=========================================================== danh sach plotstyle
(defun suaplotstyle ()	;;; mo file plot style de chinh sua
    (startapp "styexe.exe" (strcat "\"" (findfile tenplotstyle) "\"")); them dau nhay kep o dau de mo file co khoang trang
)
;=========================================================== danh sach kho giay in trong ban ve
(defun PaperList (/ PLObj PSL)
;;;get Paper Size List- danh sach kho giay: STRING
  (setq PLObj (vla-GetCanonicalMediaNames (ActLay)))
  (foreach i (vlax-safearray->list (vlax-variant-value PLObj))
    (setq PSL (append PSL (list (vla-GetLocaleMediaName (ActLay) i))))
  )
)
  ;;;--update cua ten kho giay cua may in
(defun updatekhogiay ()
  (setq chonmayin (get_tile "tenmayin"))
  (if (/= chonmayin "")
    (progn
      (setq udindex (atoi chonmayin))
      (setq MyPrinter (nth udindex dsmayin))
      (vla-put-ConfigName (ActLay) MyPrinter)
      (setq dskhogiay (PaperList))
      (start_list "khogiay" 3)
      (mapcar 'add_list dskhogiay)
      (end_list)
    )
  )
)
;zeobj
(defun zeobj (ent / minpoint maxpoint listminmax)
	(vla-getboundingbox (vlax-ename->vla-object ent) 'minpoint 'maxpoint)
	(setq  minpoint (vlax-safearray->list minpoint)
		maxpoint (vlax-safearray->list maxpoint))
  	(setq listminmax (list minpoint maxpoint))
)
;;;;;;;;;;;;;;;;;;
(defun c:xoatenmayinreg (/)
  	(vl-registry-delete "HKEY_CURRENT_USER\\INN\\tenmayin" )
)
;===========================================================================================================================
;;------------------------=={ Get Files Dialog }==----------------------;;
;;                                                                      ;;
;;  An analog of the 'getfiled' function for multiple file selection.   ;;
;;----------------------------------------------------------------------;;
;;  Author:  Lee Mac, Copyright   2012  -  www.lee-mac.com              ;;
;;----------------------------------------------------------------------;;
;;  Arguments:                                                          ;;
;;  msg - [str/nil] Dialog box label; 'Select Files' if nil or "".      ;;
;;  def - [str/nil] Default directory; dwgprefix if nil or "".          ;;
;;  ext - [str/nil] File extension filter (e.g. "dwg;lsp"); "*" if nil  ;;
;;----------------------------------------------------------------------;;
;;  Returns:  List of selected files, else nil                          ;;
;;----------------------------------------------------------------------;;
;;  Version 1.6    -    2016-03-21                                      ;;
;;----------------------------------------------------------------------;;

(defun LM:getfiles ( msg def ext / *error* dch dcl des dir dirdata lst rtn )

    (defun *error* ( msg )
        (if (= 'file (type des))
            (close des)
        )
        (if (and (= 'int (type dch)) (< 0 dch))
            (unload_dialog dch)
        )
        (if (and (= 'str (type dcl)) (findfile dcl))
            (vl-file-delete dcl)
        )
        (if (and msg (not (wcmatch (strcase msg t) "*break,*cancel*,*exit*")))
            (princ (strcat "\nError: " msg))
        )
        (princ)
    )  
 
    (if
        (and
            (setq dcl (vl-filename-mktemp nil nil ".dcl"))
            (setq des (open dcl "w"))
            (progn
                (foreach x
                   '(
                        "lst : list_box"
                        "{"
                        "    width = 40.0;"
                        "    height = 20.0;"
                        "    fixed_width = true;"
                        "    fixed_height = true;"
                        "    alignment = centered;"
                        "    multiple_select = true;"
                        "}"
                        "but : button"
                        "{"
                        "    width = 20.0;"
                        "    height = 1.8;"
                        "    fixed_width = true;"
                        "    fixed_height = true;"
                        "    alignment = centered;"
                        "}"
                        "getfiles : dialog"
                        "{"
                        "    key = \"title\"; spacer;"
                        "    : row"
                        "    {"
                        "        alignment = centered;"
                        "        : edit_box { key = \"dir\"; label = \"Folder:\"; }"
                        "        : button"
                        "        {"
                        "            key = \"brw\";"
                        "            label = \"Browse\";"
                        "            fixed_width = true;"
                        "        }"
                        "    }"
                        "    spacer;"
                        "    : row"
                        "    {"
                        "        : column"
                        "        {"
                        "            : lst { key = \"box1\"; }"
                        "            : but { key = \"add\" ; label = \"Add Files\"; }"
                        "        }"
                        "        : column {"
                        "            : lst { key = \"box2\"; }"
                        "            : but { key = \"del\" ; label = \"Remove Files\"; }"
                        "        }"
                        "    }"
                        "    spacer; ok_cancel;"
                        "}"
                    )
                    (write-line x des)
                )
                (setq des (close des))
                (< 0 (setq dch (load_dialog dcl)))
            )
            (new_dialog "getfiles" dch)
        )
        (progn
            (setq ext (if (= 'str (type ext)) (LM:getfiles:str->lst (strcase ext) ";") '("*")))
            (set_tile "title" (if (member msg '(nil "")) "Select Files" msg))
            (set_tile "dir"
                (setq dir
                    (LM:getfiles:fixdir
                        (if (or (member def '(nil "")) (not (vl-file-directory-p (LM:getfiles:fixdir def))))
                            (getvar 'dwgprefix)
                            def
                        )
                    )
                )
            )
            (setq lst (LM:getfiles:updatefilelist dir ext nil))
            (mode_tile "add" 1)
            (mode_tile "del" 1)

            (action_tile "brw"
                (vl-prin1-to-string
                   '(if (setq tmp (LM:getfiles:browseforfolder "" nil 512))
                        (setq lst (LM:getfiles:updatefilelist (set_tile "dir" (setq dir tmp)) ext rtn)
                              rtn (LM:getfiles:updateselected dir rtn)
                        )                              
                    )
                )
            )

            (action_tile "dir"
                (vl-prin1-to-string
                   '(if (= 1 $reason)
                        (setq lst (LM:getfiles:updatefilelist (set_tile "dir" (setq dir (LM:getfiles:fixdir $value))) ext rtn)
                              rtn (LM:getfiles:updateselected dir rtn)
                        )
                    )
                )
            )

            (action_tile "box1"
                (vl-prin1-to-string
                   '(
                        (lambda ( / itm tmp )
                            (if (setq itm (mapcar '(lambda ( n ) (nth n lst)) (read (strcat "(" $value ")"))))
                                (if (= 4 $reason)
                                    (cond
                                        (   (equal '("..") itm)
                                            (setq lst (LM:getfiles:updatefilelist (set_tile "dir" (setq dir (LM:getfiles:updir dir))) ext rtn)
                                                  rtn (LM:getfiles:updateselected dir rtn)
                                            )
                                        )
                                        (   (vl-file-directory-p (setq tmp (LM:getfiles:checkredirect (strcat dir "\\" (car itm)))))
                                            (setq lst (LM:getfiles:updatefilelist (set_tile "dir" (setq dir tmp)) ext rtn)
                                                  rtn (LM:getfiles:updateselected dir rtn)
                                            )
                                        )
                                        (   (setq rtn (LM:getfiles:sort (append rtn (mapcar '(lambda ( x ) (strcat dir "\\" x)) itm)))
                                                  rtn (LM:getfiles:updateselected dir rtn)
                                                  lst (LM:getfiles:updatefilelist dir ext rtn)
                                            )
                                        )
                                    )
                                    (if (vl-every '(lambda ( x ) (vl-file-directory-p (strcat dir "\\" x))) itm)
                                        (mode_tile "add" 1)
                                        (mode_tile "add" 0)
                                    )
                                )
                            )
                        )
                    )
                )
            )

            (action_tile "box2"
                (vl-prin1-to-string
                   '(
                        (lambda ( / itm )
                            (if (setq itm (mapcar '(lambda ( n ) (nth n rtn)) (read (strcat "(" $value ")"))))
                                (if (= 4 $reason)
                                    (setq rtn (LM:getfiles:updateselected dir (vl-remove (car itm) rtn))
                                          lst (LM:getfiles:updatefilelist dir ext rtn)
                                    )
                                    (mode_tile "del" 0)
                                )
                            )
                        )
                    )
                )
            )

            (action_tile "add"
                (vl-prin1-to-string
                   '(
                        (lambda ( / itm )
                            (if
                                (setq itm
                                    (vl-remove-if 'vl-file-directory-p
                                        (mapcar '(lambda ( n ) (nth n lst)) (read (strcat "(" (get_tile "box1") ")")))
                                    )
                                )
                                (setq rtn (LM:getfiles:sort (append rtn (mapcar '(lambda ( x ) (strcat dir "\\" x)) itm)))
                                      rtn (LM:getfiles:updateselected dir rtn)
                                      lst (LM:getfiles:updatefilelist dir ext rtn)
                                )
                            )
                            (mode_tile "add" 1)
                            (mode_tile "del" 1)
                        )
                    )
                )
            )

            (action_tile "del"
                (vl-prin1-to-string
                   '(
                        (lambda ( / itm )
                            (if (setq itm (read (strcat "(" (get_tile "box2") ")")))
                                (setq rtn (LM:getfiles:updateselected dir (LM:getfiles:removeitems itm rtn))
                                      lst (LM:getfiles:updatefilelist dir ext rtn)
                                )
                            )
                            (mode_tile "add" 1)
                            (mode_tile "del" 1)
                        )
                    )
                )
            )
         
            (if (zerop (start_dialog))
                (setq rtn nil)
            )
        )
    )
    (*error* nil)
    rtn
)
(defun LM:getfiles:listbox ( key lst )
    (start_list key)
    (foreach x lst (add_list x))
    (end_list)
    lst
)
(defun LM:getfiles:listfiles ( dir ext lst )
    (vl-remove-if '(lambda ( x ) (member (strcat dir "\\" x) lst))
        (cond
            (   (cdr (assoc dir dirdata)))
            (   (cdar
                    (setq dirdata
                        (cons
                            (cons dir
                                (append
                                    (LM:getfiles:sortlist (vl-remove "." (vl-directory-files dir nil -1)))
                                    (LM:getfiles:sort
                                        (if (member ext '(("") ("*")))
                                            (vl-directory-files dir nil 1)
                                            (vl-remove-if-not
                                                (function
                                                    (lambda ( x / e )
                                                        (and
                                                            (setq e (vl-filename-extension x))
                                                            (setq e (strcase (substr e 2)))
                                                            (vl-some '(lambda ( w ) (wcmatch e w)) ext)
                                                        )
                                                    )
                                                )
                                                (vl-directory-files dir nil 1)
                                            )
                                        )
                                    )
                                )
                            )
                            dirdata
                        )
                    )
                )
            )
        )
    )
)
(defun LM:getfiles:checkredirect ( dir / itm pos )
    (cond
        (   (vl-directory-files dir) dir)
        (   (and
                (=  (strcase (getenv "UserProfile"))
                    (strcase (substr dir 1 (setq pos (vl-string-position 92 dir nil t))))
                )
                (setq itm
                    (cdr
                        (assoc (substr (strcase dir t) (+ pos 2))
                           '(
                                ("my documents" . "Documents")
                                ("my pictures"  . "Pictures")
                                ("my videos"    . "Videos")
                                ("my music"     . "Music")
                            )
                        )
                    )
                )
                (vl-file-directory-p (setq itm (strcat (substr dir 1 pos) "\\" itm)))
            )
            itm
        )
        (   dir   )
    )
)
(defun LM:getfiles:sort ( lst )
    (apply 'append
        (mapcar 'LM:getfiles:sortlist
            (vl-sort
                (LM:getfiles:groupbyfunction lst
                    (lambda ( a b / x y )
                        (and
                            (setq x (vl-filename-extension a))
                            (setq y (vl-filename-extension b))
                            (= (strcase x) (strcase y))
                        )
                    )
                )
                (function
                    (lambda ( a b / x y )
                        (and
                            (setq x (vl-filename-extension (car a)))
                            (setq y (vl-filename-extension (car b)))
                            (< (strcase x) (strcase y))
                        )
                    )
                )
            )
        )
    )
)
(defun LM:getfiles:sortlist ( lst )
    (mapcar (function (lambda ( n ) (nth n lst)))
        (vl-sort-i (mapcar 'LM:getfiles:splitstring lst)
            (function
                (lambda ( a b / x y )
                    (while
                        (and
                            (setq x (car a))
                            (setq y (car b))
                            (= x y)
                        )
                        (setq a (cdr a)
                              b (cdr b)
                        )
                    )
                    (cond
                        (   (null x) b)
                        (   (null y) nil)
                        (   (and (numberp x) (numberp y)) (< x y))
                        (   (numberp x))
                        (   (numberp y) nil)
                        (   (< x y))
                    )
                )
            )
        )
    )
)
(defun LM:getfiles:groupbyfunction ( lst fun / tmp1 tmp2 x1 )
    (if (setq x1 (car lst))
        (progn
            (foreach x2 (cdr lst)
                (if (fun x1 x2)
                    (setq tmp1 (cons x2 tmp1))
                    (setq tmp2 (cons x2 tmp2))
                )
            )
            (cons (cons x1 (reverse tmp1)) (LM:getfiles:groupbyfunction (reverse tmp2) fun))
        )
    )
)
(defun LM:getfiles:splitstring ( str )
    (
        (lambda ( l )
            (read
                (strcat "("
                    (vl-list->string
                        (apply 'append
                            (mapcar
                                (function
                                    (lambda ( a b c )
                                        (cond
                                            (   (member b '(45 46 92))
                                                (list 32)
                                            )
                                            (   (< 47 b 58)
                                                (list b)
                                            )
                                            (   (list 32 34 b 34 32))
                                        )
                                    )
                                )
                                (cons nil l) l (append (cdr l) '(( )))
                            )
                        )
                    )
                    ")"
                )
            )
        )
        (vl-string->list (strcase str))
    )
)
(defun LM:getfiles:browseforfolder ( msg dir flg / err fld pth shl slf )
    (setq err
        (vl-catch-all-apply
            (function
                (lambda ( / app hwd )
                    (if (setq app (vlax-get-acad-object)
                              shl (vla-getinterfaceobject app "shell.application")
                              hwd (vl-catch-all-apply 'vla-get-hwnd (list app))
                              fld (vlax-invoke-method shl 'browseforfolder (if (vl-catch-all-error-p hwd) 0 hwd) msg flg dir)
                        )
                        (setq slf (vlax-get-property fld 'self)
                              pth (LM:getfiles:fixdir (vlax-get-property slf 'path))
                        )
                    )
                )
            )
        )
    )
    (if slf (vlax-release-object slf))
    (if fld (vlax-release-object fld))
    (if shl (vlax-release-object shl))
    (if (vl-catch-all-error-p err)
        (prompt (vl-catch-all-error-message err))
        pth
    )
)
(defun LM:getfiles:full->relative ( dir path / p q )
    (setq dir (vl-string-right-trim "\\" dir))
    (cond
        (   (and
                (setq p (vl-string-position 58  dir))
                (setq q (vl-string-position 58 path))
                (/= (strcase (substr dir 1 p)) (strcase (substr path 1 q)))
            )
            path
        )
        (   (and
                (setq p (vl-string-position 92  dir))
                (setq q (vl-string-position 92 path))
                (= (strcase (substr dir 1 p)) (strcase (substr path 1 q)))
            )
            (LM:getfiles:full->relative (substr dir (+ 2 p)) (substr path (+ 2 q)))
        )
        (   (and
                (setq q (vl-string-position 92 path))
                (= (strcase dir) (strcase (substr path 1 q)))
            )
            (strcat ".\\" (substr path (+ 2 q)))
        )
        (   (= "" dir)
            path
        )
        (   (setq p (vl-string-position 92 dir))
            (LM:getfiles:full->relative (substr dir (+ 2 p)) (strcat "..\\" path))
        )
        (   (LM:getfiles:full->relative "" (strcat "..\\" path)))
    )
)
(defun LM:getfiles:str->lst ( str del / pos )
    (if (setq pos (vl-string-search del str))
        (cons (substr str 1 pos) (LM:getfiles:str->lst (substr str (+ pos 1 (strlen del))) del))
        (list str)
    )
)
(defun LM:getfiles:updatefilelist ( dir ext lst )
    (LM:getfiles:listbox "box1" (LM:getfiles:listfiles dir ext lst))
)
(defun LM:getfiles:updateselected ( dir lst )
    (LM:getfiles:listbox "box2" (mapcar '(lambda ( x ) (LM:getfiles:full->relative dir x)) lst))
    lst
)
(defun LM:getfiles:updir ( dir )
    (substr dir 1 (vl-string-position 92 dir nil t))
)
(defun LM:getfiles:fixdir ( dir )
    (vl-string-right-trim "\\" (vl-string-translate "/" "\\" dir))
)
(defun LM:getfiles:removeitems ( itm lst / idx )
    (setq idx -1)
    (vl-remove-if '(lambda ( x ) (member (setq idx (1+ idx)) itm)) lst)
)
;===========================================================================================================================
(defun infd (/	*error*	dirlst dirpath dwgname files ofile plotdir scrfile cm)
 	(setq cm (getvar 'CMDECHO))
  	(setvar 'CMDECHO 0)
  (defun *error* (msg)
    (if	ofile
      (close ofile)
    )
    (cond ((not msg))
	  ((member msg '("Function cancelled" "quit / exit abort")))
	  ((princ (strcat "\n** Error: " msg " ** ")))
    )
    (princ)
  )
	(setq files (LM:getfiles "L\U+1EF1a ch\U+1ECDn c\U+00E1c b\U+1EA3n v\U+1EBD c\U+1EA7n in:" "" "dwg"))
	(setq dwgname (strcat (getvar "dwgprefix") (getvar "dwgname")))
	(if (/= (vl-position dwgname files) nil)
		(progn
			(setq files (vl-remove dwgname files)); xoa ban ve dang mo trong list danh sach ban ve can in
			(inn1) ; Goi lenh in cho ban ve dang mo
		)
	);end if
    (if (= (getvar 'SDI) 1)
		(setvar 'SDI 0)
    )
	(setvar 'BACKGROUNDPLOT 2)
    (setq scrfile (strcat (getenv "Temp") "\\INN.scr")
	      ofile   (open scrfile "w")
    )
      (foreach file files
		(setq dwgname (strcat "\"" file "\""))
		(print dwgname)
		(write-line "_.open" ofile)
		(write-line dwgName ofile)
		(write-line "(c:AutoLoadAllLisps)" ofile)
		(write-line "(inn1)" ofile)
		(write-line "(close_drawing_inn1)" ofile)
      )
      (close ofile)
      (command "_.script" scrfile)
  (setvar 'CMDECHO cm)
  (princ)
)
;===========================================================================================================================
(defun close_drawing_inn1 ()
	(if (/= (getvar 'DBMOD) 0)
		(command "_.close" "_Y")
		(command "_.close")
	)
	(command "_.close" "_Y")
)
;===========================================================================================================================
(defun create_dialog_INN ()

(setq fname (vl-filename-mktemp "INN.dcl"))

(setq fn (open fname "w"))

(write-line "INN : dialog { label = \"   INN - Quickly Print Multiple Drawings by NK\";
   : column {
      : boxed_column {  label = \"Setting\";
	     : popup_list {key = \"tenmayin\";label = \"Printer         \";fixed_width_font = fasle;value = \"\";}
	     : popup_list { key = \"khogiay\";label = \"Paper Size  \";  fixed_width_font = fasle;value = \"\";}
	     :row {
	     	: popup_list { key = \"plotstyle\";label = \"Plot Style     \"; width = 60; fixed_width_font = fasle;value = \"\";}
	        : button {key = \"editplotstyle\";label = \" Edit \" ;is_default = false;}
	      }
		 :row {
            : edit_box {key = \"tenblocktitle\"; label = \"Block Name\"; width = 60;fixed_width_font = fasle;}
            : button {key = \"getblock\";label = \"Pick\";is_default = false;}
		 }
		}
       : boxed_row {
	    : button {key = \"preview\";label = \" Preview \"; height = 2.5;is_default = false;}	
       	: button { key = \"print\"; label = \"    Print    \";height = 2.5;is_default = true;}
       	: button {key = \"printfd\";label = \"PrintFolders\";height = 2.5;is_default = false;}
	    : button {key = \"cancel\"; label = \" Cancel \";height = 2.5;is_default = false;is_cancel = true;}              
       }
       : text { value = \"   Phuong Thanh Tranconsin - kieulinhnghia@gmail.com\";}
   }
}" fn)

(close fn)

);defun