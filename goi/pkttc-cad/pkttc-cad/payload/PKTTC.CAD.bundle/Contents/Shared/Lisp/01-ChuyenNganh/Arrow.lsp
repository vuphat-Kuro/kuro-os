(or *arrow_color* (setq *arrow_color* 1))

;Leemac https://www.cadtutor.net/forum/topic/35234-lisp-to-draw-an-arrow/?do=findComment&comment=286439
(defun c:ar1 ( / di en gr l1 l2 nm p1 p2 )
	(pk:begin "AR1" '("CECOLOR" "OSMODE" "CMDECHO") T nil)
	(setvar 'cecolor (itoa (if (> *arrow_color* 254) (setq *arrow_color* 1)(setq *arrow_color* (1+ *arrow_color*)))))
   (if
       (and
           (setq p1 (getpoint "\n1st Point: "))
           (setq p2 (getpoint "\n2nd Point: " p1))
       )
       (progn
           (setq di (/ (distance p1 p2) 3.0)
                 nm (trans '(0. 0. 1.) 1 0 t)
           )
           (setq en
               (entget
                   (entmakex
                       (append
                           (list
                              '(0 . "LWPOLYLINE")
                              '(100 . "AcDbEntity")
                              '(100 . "AcDbPolyline")
                              '(90 . 3)
                              '(70 . 0)
                           )
                           (setq l1
                               (list
                                   (cons 10 (trans p1 1 nm))
                                   (cons 10 (trans (polar p2 (angle p2 p1) di) 1 nm))
                                   (cons 40 (/ di 2.0))
                                  '(41 . 0.0)
                                   (cons 10 (trans p2 1 nm))
                                   (cons 210 nm)
                               )
                           )
                       )
                   )
               )
           )
           (setq l2
               (list
                   (cons 10 (trans p1 1 nm))
                  '(40 . 0.0)
                   (cons 41 (/ di 2.0))
                   (cons 10 (trans (polar p1 (angle p1 p2) di) 1 nm))
                   (cons 10 (trans p2 1 nm))
                   (cons 210 nm)
               )
           )
           (setq en (reverse (member (assoc 39 en) (reverse en))))
           (princ "\nChoose Arrow End...")
           (while (= 5 (car (setq gr (grread t 13 0))))
               (entmod
                   (append en
                       (if (< (distance (cadr gr) p2) (distance (cadr gr) p1)) l1 l2)
                   )
               )
           )
       )                    
   )
(pk:end)
   (princ)
)






;Alanj https://www.cadtutor.net/forum/topic/35234-lisp-to-draw-an-arrow/?do=findComment&comment=286408
(defun c:Ar2 (/ _group _dist lastentity p1 p2 ent obj gr coords pt)
	(pk:begin "AR2" '("CECOLOR" "OSMODE" "CMDECHO") T nil)
	(setvar 'cecolor (itoa (if (> *arrow_color* 254) (setq *arrow_color* 1)(setq *arrow_color* (1+ *arrow_color*)))))
 ;; Draw quick arrow
 ;; Alan J. Thompson, 03.13.11
 (defun _group (l)
   (if (caddr l)
     (cons (list (car l) (cadr l) (caddr l)) (_group (cdddr l)))
   )
 )

 (defun _dist (a b) (distance (list (car a) (cadr a)) (list (car b) (cadr b))))

 (setq lastentity (entlast))
 (if (and (setq p1 (getpoint "\nSpecify first point: "))
          (setq p2 (getpoint p1 "\nSpecity next point: "))
          (vl-cmdf "_.leader" "_non" p2 "_non" p1 "" "" "_N")
          (not (equal lastentity (setq ent (entlast))))
          (setq obj (vlax-ename->vla-object ent))
     )
   (while (eq 5 (car (setq gr (grread T 15 0))))
     (redraw)
     (grdraw (cadr gr)
             (trans (vlax-curve-getClosestPointTo ent (setq pt (trans (cadr gr) 1 0))) 0 1)
             3
             -1
     )
     (if
       (equal
         (last (setq coords (_group (vlax-get obj 'Coordinates))))
         (car (vl-sort coords (function (lambda (a b) (< (_dist a pt) (_dist b pt))))))
       )
        (vlax-put obj 'Coordinates (apply (function append) (reverse coords)))
     )
     (grdraw (cadr gr) (trans (car coords) 0 1) 1 -1)
   )
 )
 (redraw)
 (pk:end)
 (princ)
)











;hanhphuc https://www.cadtutor.net/forum/topic/70525-arrow-lisp/?do=findComment&comment=566169

(defun c:Ar3 ( / p1 p2 w)
	(pk:begin "AR3" '("CECOLOR" "OSMODE" "CMDECHO" "OSNAPZ") T nil)
	(setvar 'cecolor (itoa (if (> *arrow_color* 254) (setq *arrow_color* 1)(setq *arrow_color* (1+ *arrow_color*)))))
  ;;PARR.lsp
  ;; 1:5 factor, eg: width 200 x 5 = length 1000
  (ai_sysvar '("OSNAPZ" . 1) )
       (and 
       (setq p1 (getpoint "\nSpecify P1: "))
       (setq p2 (getpoint p1 "\nSpecify P2: "))
       (setq w (* 0.2 (distance p1 p2)))
       (mapcar '(lambda (p) (set p (trans (eval p) 1 0))) '(p1 p2))
       (entmakex
         (vl-list* '(0 . "LWPOLYLINE")
                   '(100 . "AcDbEntity")
                   '(100 . "AcDbPolyline")
                   '(70 . 0)
                   '(90 . 3)
                   (apply 'append
                          (mapcar '(lambda (a b c) (list (cons 10 a) (cons 40 b) (cons 41 c)))
                                  (list p1 (polar p1 (angle p1 p2) (- (distance p1 p2) (* 2.5 w))) p2)
                                  (list w (* 2.5 w) 0.0)
                                  (list w 0.0 0.0)
                          )
                   )
         )
       )
  )
  (ai_sysvar nil )
  (pk:end)
  (princ)
)





(defun c:Ar4
      (/ _group _getPoints _arrow _closestpt AT:Arrow lastentity AT:Midpoint lst ent obj gr coords)
	(pk:begin "AR4" '("CECOLOR" "OSMODE" "CMDECHO") T nil)
	(setvar 'cecolor (itoa (if (> *arrow_color* 254) (setq *arrow_color* 1)(setq *arrow_color* (1+ *arrow_color*)))))
	
 (defun _group (l)
   (if (caddr l)
     (cons (list (car l) (cadr l) (caddr l)) (_group (cdddr l)))
   )
 )

 (defun _getPoints (/ lst pt)
   (if (car (setq lst (list (getpoint "\nSpecify first point: "))))
     ((lambda (color)
        (while (setq pt (getpoint (car lst) "\nSpecify next point: "))
          (redraw)
          (mapcar (function (lambda (a b) (and a b (grdraw a b color -1))))
                  (setq lst (cons pt lst))
                  (cdr lst)
          )
          (AT:Arrow (car lst) (angle (cadr lst) (car lst)))
        )
        (redraw)
        lst
      )
       (cdr (assoc 62 (tblsearch "LAYER" (getvar 'CLAYER))))
     )
   )
 )

 (defun _arrow (lst)
   (mapcar
     (function
       (lambda (a b)
         (and a b (AT:Arrow (trans (AT:MidPoint a b) 0 1) (angle (trans b 0 1) (trans a 0 1))))
       )
     )
     lst
     (cdr lst)
   )
 )

 (defun _closestpt (lst p)
   (car (vl-sort lst (function (lambda (a b) (< (distance a p) (distance b p))))))
 )

 (defun AT:Arrow (#Location #Angle / #Size #Point1 #Point2 #Point3)
   ;; Display directional arrow
   ;; #Location - arrow placement point
   ;; #Angle - arrow directional angle
   ;; Alan J. Thompson, 04.28.09
   (setq #Size   (* (getvar "viewsize") 0.02)
         #Point1 (polar #Location #Angle #Size)
         #Point2 (polar #Location (+ #Angle (* pi 0.85)) #Size)
         #Point3 (polar #Location (+ #Angle (* pi 1.15)) #Size)
   )
   (grvecs (list 4 #Point1 #Point2 #Point2 #Point3 #Point3 #Point1))
   #Location
 )


 (defun AT:Midpoint (p1 p2)
   ;; Midpoint between two points
   ;; Alan J. Thompson, 04.23.09
   (mapcar (function (lambda (a b) (/ (+ a b) 2.))) p1 p2)
 )

 (setq lastentity (entlast))
 (if (and (setq lst (_getPoints))
          (progn (vl-cmdf "_.leader") (foreach p lst (vl-cmdf "_non" p)) (vl-cmdf "" "" "_N"))
          (not (equal lastentity (setq ent (entlast))))
          (setq obj (vlax-ename->vla-object ent))
     )
   (while (eq 5 (car (setq gr (grread T 15 0))))
     (redraw)
     (grdraw (cadr gr) (trans (vlax-curve-getClosestPointTo ent (trans (cadr gr) 1 0)) 0 1) 3 -1)
     (grdraw (cadr gr) (trans (car (setq coords (_group (vlax-get obj 'Coordinates)))) 0 1) 1 -1)
     (_arrow coords)
     (if (equal (last coords) (_closestpt coords (trans (cadr gr) 1 0)))
       (vlax-put obj 'Coordinates (apply (function append) (reverse coords)))
     )
   )
 )
 (redraw)
 (pk:end)
 (princ)
)






; ;https://forums.autodesk.com/t5/visual-lisp-autolisp-and-general/arrow-on-line-pline/td-p/10341851

; (defun c:arrow_on_polyline ( / *error* pick_line rad_to_deg adoc arr_dis sc old_dia old_req e dist len po pt1 pt2 i ang);
; (defun *error* ( msg )
	; (if (not (member msg '("Function cancelled" "quit / exit abort")))
		; (princ)
	; )
	; (setvar 'attdia old_dia)
	; (setvar 'attreq old_req)
	; (setvar 'cmdecho 1)
	; (if (and adoc) (vla-endundomark adoc))
	; (princ)
; )

; (defun pick_line( / eo)
	; (setq e (car(entsel "\nSelect polyline to place arrows >")))
	; (if (and (not e) (= (getvar 'Errno) 7)) (pick_line))
	; (if (and e)(setq eo (vlax-ename->vla-object e)))
	; (if		
		; (not 
			; (member (vlax-get eo 'ObjectName) (list "AcDbLine" "AcDb2dPolyline" "AcDbPolyline" "AcDbSpline"))
		; )				
		; (pick_line)
	; )
	; (cond 
		; ((or(= (vlax-get eo 'ObjectName) "AcDb2dPolyline")
			; (= (vlax-get eo 'ObjectName) "AcDbSpline"))
			; (command "_.splinedit" e "_P" 4)
			; (setq eo (vlax-ename->vla-object (entlast)))
		; )						
	; )
	; eo
; )
; (defun rad_to_deg (rad)(* 180.0 (/ rad pi)))
; (setq adoc (vla-get-activedocument (vlax-get-acad-object))) 
; (setq arr_dis (getdist "\nArrow symbol distance > "))
; (setq sc (getdist "\nArrow symbol scale >"))
; (setq old_dia (getvar 'attdia))
; (setq old_req (getvar 'attreq))
; (setvar 'cmdecho 0)
; (setvar 'attdia 0)
; (setvar 'attreq 1)
; (vla-endundomark adoc)
; (vla-startundomark adoc)
; (while (setq po (pick_line) i -1)
	; (setq len (vlax-get po 'Length))
	; (while (> (setq dist (- len (* (setq i (1+ i)) arr_dis))) (* sc 0.2))
		; (setq pt1 (vlax-curve-getPointAtDist po dist) pt2 (vlax-curve-getPointAtDist po (- dist (* sc 0.2))) ang (rad_to_deg(angle pt2  pt1 )))
		; (command "_.insert" "_ar" pt1 sc sc ang)
	; )
; )
; (setvar 'attdia old_dia)
; (setvar 'attreq old_req)
; (setvar 'cmdecho 1)
; (vla-endundomark adoc)
; (princ)
; )




;
;;---------------------------=={ Arrow Arc }==--------------------------;;
;;                                                                      ;;
;;  This program enables the user to construct an arc with arrowheads   ;;
;;  at each end point or at both end points, with the arrowheads        ;;
;;  aligned with the arc.                                               ;;
;;                                                                      ;;
;;  Upon issuing the command syntax 'aarc' (Arrow Arc) at the AutoCAD   ;;
;;  command-line, the user may construct an arc with the same options   ;;
;;  available as the standard in-built AutoCAD ARC command.             ;;
;;                                                                      ;;
;;  If the constructed arc is long enough to accommodate one or two     ;;
;;  arrowheads, the program will proceed to generate a 2D Polyline      ;;
;;  (LWPolyline) arc segment with additional segments of varying width  ;;
;;  at the start and/or end point forming the arrowheads.               ;;
;;                                                                      ;;
;;  The dimensions of the resulting arrowheads and the option to        ;;
;;  determine whether the arrowheads are created at the start of the    ;;
;;  arc, end of the arc, or at both the start & end, may be altered     ;;
;;  using the 'aarcsettings' command; these parameters will be          ;;
;;  remembered between drawing sessions.                                ;;
;;                                                                      ;;
;;  This program will also perform successfully under all UCS & View    ;;
;;  configurations.                                                     ;;
;;----------------------------------------------------------------------;;
;;  Author:  Lee Mac, Copyright © 2016  -  www.lee-mac.com              ;;
;;----------------------------------------------------------------------;;
;;  Version 1.0    -    2012-07-17                                      ;;
;;                                                                      ;;
;;  - First release.                                                    ;;
;;----------------------------------------------------------------------;;
;;  Version 1.1    -    2013-05-26                                      ;;
;;                                                                      ;;
;;  - Added 'aarcsettings' command to enable the user to alter the      ;;
;;    arrow length & width without modifying the code.                  ;;
;;----------------------------------------------------------------------;;
;;  Version 1.2    -    2016-02-27                                      ;;
;;                                                                      ;;
;;  - Program modified to allow the user to specify whether to create   ;;
;;    an arrowhead at the start or end of the arc, or at both.          ;;
;;----------------------------------------------------------------------;;

(defun c:ar5 ( / an1 an2 an3 ang arl arw cen ent enx flg rad typ )
    (pk:begin "AR5" '("CECOLOR" "CMDECHO") T nil)
    (setvar 'cecolor (itoa (if (> *arrow_color* 254) (setq *arrow_color* 1)(setq *arrow_color* (1+ *arrow_color*)))))
    ;; error handled by pk:begin

    (if (not (and (setq arl (getenv "LMac\\aarcl")) (setq arl (distof arl 2))))
        (setq arl 1.0)
    )
    (if (not (and (setq arw (getenv "LMac\\aarcw")) (setq arw (distof arw 2))))
        (setq arw 0.5)
    )
    (if (not (and (setq typ (getenv "LMac\\aarct")) (member typ '("Start" "End" "Both"))))
        (setq typ "Both")
    )
    (princ
        (strcat
            "\nArrow Length: " (rtos arl 2) " | Width: " (rtos arw 2) " | Arrowheads: " typ
            "\nType \"aarcsettings\" to alter settings.\n"
        )
    )
    (setq ent (entlast))
    (command "_.arc")
    (while (= 1 (logand 1 (getvar 'cmdactive)))
        (command "\\")
    )
    (if (not (eq ent (setq ent (entlast))))
        (progn
            (setq enx (entget ent)
                  cen (cdr (assoc 10 enx))
                  rad (cdr (assoc 40 enx))
                  an1 (cdr (assoc 50 enx))
                  an2 (cdr (assoc 51 enx))
                  an3 (/ arl rad)
                  ang (rem (+ pi pi (- an2 an1)) (+ pi pi))
                  flg (equal (trans (getvar 'lastpoint) 1 ent) (polar cen an1 rad) 1e-3)
            )
            (if (< arl (* rad ang (if (= typ "Both") 0.5 1.0)))
                (if
                    (entmake
                        (append
                            (list
                               '(000 . "LWPOLYLINE")
                               '(100 . "AcDbEntity")
                               '(100 . "AcDbPolyline")
                                (cons 90 (if (= "Both" typ) 4 3))
                               '(070 . 0)
                                (cons 010 (polar cen an1 rad))
                               '(040 . 0.0)
                            )
                            (cond
                                (   (or (and flg (= "Start" typ)) (and (not flg) (= "End" typ)))
                                    (list
                                       '(041 . 0.0)
                                        (cons 042 (tan (/ (- ang an3) 4.0)))
                                        (cons 010 (polar cen (- an2 an3) rad))
                                        (cons 040 arw)
                                       '(041 . 0.0)
                                        (cons 042 (tan (/ an3 4.0)))
                                    )
                                )
                                (   (= "Both" typ)
                                    (list
                                        (cons 041 arw)
                                        (cons 042 (tan (/ an3 4.0)))
                                        (cons 010 (polar cen (+ an1 an3) rad))
                                       '(040 . 0.0)
                                       '(041 . 0.0)                         
                                        (cons 042 (tan (/ (- ang an3 an3) 4.0)))
                                        (cons 010 (polar cen (- an2 an3) rad))
                                        (cons 040 arw)
                                       '(041 . 0.0)
                                        (cons 042 (tan (/ an3 4.0)))
                                    )
                                )
                                (   (list
                                        (cons 041 arw)
                                        (cons 042 (tan (/ an3 4.0)))
                                        (cons 010 (polar cen (+ an1 an3) rad))
                                       '(040 . 0.0)
                                       '(041 . 0.0)
                                        (cons 042 (tan (/ (- ang an3) 4.0)))
                                    )
                                )
                            )
                            (list
                                (cons 010 (polar cen an2 rad))
                                (cons 210 (trans '(0.0 0.0 1.0) 1 0 t))
                            )
                        )
                    )
                    (entdel ent)
                )
                (princ "\nArc too short to accommodate arrow(s).")
            )
        )
    )
    (pk:end)
    (princ)
)

;;----------------------------------------------------------------------;;

(defun c:aarcsettings ( / tmp )
    (initget 6)
    (if (setq tmp (getdist (strcat "\nSpecify Arrow Length <" (cond ((getenv "LMac\\aarcl")) ("1.0")) ">: ")))
        (setenv "LMac\\aarcl" (rtos tmp 2))
    )
    (initget 6)
    (if (setq tmp (getdist (strcat "\nSpecify Arrow Width <" (cond ((getenv "LMac\\aarcw")) ("0.5")) ">: ")))
        (setenv "LMac\\aarcw" (rtos tmp 2))
    )
    (initget "Start End Both")
    (if (setq tmp (getkword (strcat "\nArrows at [Start/End/Both] <" (cond ((getenv "LMac\\aarct")) ("Both")) ">: ")))
        (setenv "LMac\\aarct" tmp)
    )
    (princ)
)    
  
;;----------------------------------------------------------------------;;
  
(defun tan ( x )
    (if (not (equal 0.0 (cos x) 1e-10))
        (/ (sin x) (cos x))
    )
)

;;----------------------------------------------------------------------;;


;;----------------------------------------------------------------------;;
;;                             End of File                              ;;
;;----------------------------------------------------------------------;;





















(defun c:ar6 (/ DrawEndArrowHead DrawStartArrowHead ActDoc CurSpc Dist ArSty Pt PtList StList Ang EndList
PtList+ PtList- oPt nPt tempPt oAng oAng+ oAng- oPt+ oPt- nPt+ nPt- cAng cAng+ cAng-
tempPt+ tempPt- ntemp+ ntemp- Pt+ Pt- PolyPtList AlignX AlignY AlignZ DistX DistY DistZ tempList cnt ntempPt+ ntempPt- EndPtList StPtList tempPtList)
(pk:begin "AR6" '("CECOLOR" "ORTHOMODE" "CMDECHO" "OSMODE") T nil)
	(setvar 'cecolor (itoa (if (> *arrow_color* 254) (setq *arrow_color* 1)(setq *arrow_color* (1+ *arrow_color*)))))
	
(vl-load-com)
; Draw a polyline arrow, now shown as you move the cursor
;; error handled by pk:begin
;---------------------------------------------------------------------------------------------------------
(defun GetCurrentSpace (Doc / BlkCol SpaceList CurSpace ActSpace temp1)
; Returns the "block object" for the active space
; Thanks to Jeff Mishler
(if (= (getvar "cvport") 1)
(vla-get-PaperSpace Doc)
(vla-get-ModelSpace Doc)
)
)
;---------------------------------------------------------------------------------------------------------
(defun AlignX (pt1 pt2)
(list
(car pt1)
(cadr pt2)
(caddr pt2)
)
)
;---------------------------------------------------------------------------------------------------------
(defun AlignY (pt1 pt2)
(list
(car pt2)
(cadr pt1)
(caddr pt2)
)
)
;---------------------------------------------------------------------------------------------------------
(defun AlignZ (pt1 pt2)
(list
(car pt2)
(cadr pt2)
(caddr pt1)
)
)
;---------------------------------------------------------------------------------------------------------
(defun DrawEndArrowHead (Stpt CurPt ArrHeadDist ReturnPoints / Ang -Ang tempPt Ang+ Ang- Pt+ Pt-)
(setq Ang (angle StPt CurPt))
(setq -Ang (rem (+ Ang pi) (* pi 2.0)))
(setq tempPt (polar CurPt -Ang (* ArrHeadDist 2.0)))
(setq Ang+ (rem (+ Ang (* pi 0.5)) (* pi 2.0)))
(setq Ang- (rem (+ Ang (* pi 1.5)) (* pi 2.0)))
(setq Pt+ (polar tempPt Ang+ (* ArrHeadDist 0.5)))
(setq Pt- (polar tempPt Ang- (* ArrHeadDist 0.5)))
(grvecs
(list
1 Pt+ (polar Pt+ Ang+ (* ArrHeadDist 0.5))
1 (polar Pt+ Ang+ (* ArrHeadDist 0.5)) CurPt
1 CurPt (polar Pt- Ang- (* ArrHeadDist 0.5))
1 (polar Pt- Ang- (* ArrHeadDist 0.5)) Pt-
)
)
(if ReturnPoints
(list
(polar Pt+ Ang+ (* ArrHeadDist 0.5))
CurPt
(polar Pt- Ang- (* ArrHeadDist 0.5))
)
(list Pt+ Pt-)
)
)
;-------------------------------------------------------------------------------------------------------------------
(defun DrawStartArrowHead (StPt CurPt ArrHeadDist ReturnPoints / Ang -Ang tempPt Ang+ Ang- Pt+ Pt- Pt+2 Pt-2)
(setq Ang (angle CurPt StPt))
(setq -Ang (rem (+ Ang pi) (* pi 2.0)))
(setq tempPt (polar StPt -Ang (* ArrHeadDist 2.0)))
(setq Ang+ (rem (+ Ang (* pi 0.5)) (* pi 2.0)))
(setq Ang- (rem (+ Ang (* pi 1.5)) (* pi 2.0)))
(setq Pt+ (polar tempPt Ang+ (* ArrHeadDist 0.5)))
(setq Pt- (polar tempPt Ang- (* ArrHeadDist 0.5)))
(grvecs
(list
1 Pt+ (polar Pt+ Ang+ (* ArrHeadDist 0.5))
1 (polar Pt+ Ang+ (* ArrHeadDist 0.5)) StPt
1 StPt (polar Pt- Ang- (* ArrHeadDist 0.5))
1 (polar Pt- Ang- (* ArrHeadDist 0.5)) Pt-
)
)
(if ReturnPoints
(list
(polar Pt+ Ang+ (* ArrHeadDist 0.5))
StPt
(polar Pt- Ang- (* ArrHeadDist 0.5))
)
(list Pt- Pt+)
)
)
;-------------------------------------------------------------------------------------------------------------------
(setq ActDoc (vla-get-ActiveDocument (vlax-get-Acad-Object)))
;; Undo handled by pk:begin
(setq CurSpc (GetCurrentSpace ActDoc))
(initget "Single Double")
(setq Dist (getdist "\n Enter width [<Single>/Double arrow head]: "))
(if (= (type Dist) 'STR)
(progn
(setq ArSty Dist)
(setq Dist (getdist "\n Enter width: "))
)
(setq ArSty "Single")
)
(setq Pt (getpoint "\n Select starting point: "))
(setq PtList (list Pt))
(while
(and
PtList
Pt
ArSty
Dist
(not (prompt "\r Select next point [right click to exit / Undo]: "))
(not (vl-position (car (setq tempList (grread T 0))) '(11 25)))
)
(cond
((equal (car tempList) 2)
(cond
((equal (cadr tempList) 15)
(setvar "orthomode" (abs (1- (getvar "orthomode"))))
)
((and (> (length PtList) 1) (vl-position (cadr tempList) '(85 117)))
(setq PtList (cdr PtList))
(setq PtList+ (cdr PtList+))
(setq PtList- (cdr PtList-))
(redraw)
(if (= ArSty "Double")
(DrawStartArrowHead (last PtList) (nth (- (length PtList) 2) PtList) Dist nil)
(grdraw (car StList) (cadr StList) 1)
)
(setq EndList (DrawEndArrowHead (car PtList) (polar tempPt cAng (* Dist 2.0)) Dist nil))
(setq cnt 0)
(while (< (1+ cnt) (length PtList+))
(grdraw (nth cnt PtList+) (nth (1+ cnt) PtList+) 1)
(grdraw (nth cnt PtList-) (nth (1+ cnt) PtList-) 1)
(setq cnt (1+ cnt))
)
)
(t (print tempList))
)
)
((and (equal (length PtList) 1) (or (equal (car tempList) 5) (equal (car tempList) 3)))
(setq tempPt (cadr tempList))
(setq DistX (abs (- (car Pt) (car tempPt))))
(setq DistY (abs (- (cadr Pt) (cadr tempPt))))
(setq DistZ (abs (- (caddr Pt) (caddr tempPt))))
(if (equal (getvar "orthomode") 1)
(setq tempPt
(cond
((and (> DistX DistY) (> DistX DistZ))
(AlignY Pt tempPt)
)
((and (> DistY DistZ) (> DistY DistX))
(AlignX Pt tempPt)
)
((and (> DistZ DistX) (> DistZ DistY))
(AlignZ Pt tempPt)
)
)
)
)
(if (and tempPt (not (equal Pt tempPt 0.0001)))
(progn
(if (= ArSty "Double")
(setq StList (DrawStartArrowHead Pt tempPt Dist nil))
(progn
(setq Ang (angle Pt tempPt))
(setq StList
(list
(polar Pt (rem (+ Ang (* pi 0.5)) (* pi 2.0)) (* Dist 0.5))
(polar Pt (rem (+ Ang (* pi 1.5)) (* pi 2.0)) (* Dist 0.5))
)
)
)
)
(cond
((equal (car tempList) 5)
(redraw)
(if (= ArSty "Double")
(DrawStartArrowHead Pt tempPt Dist nil)
(grdraw (car StList) (cadr StList) 1)
)
(setq EndList (DrawEndArrowHead Pt tempPt Dist nil))
(grdraw (car StList) (car EndList) 1)
(grdraw (cadr StList) (cadr EndList) 1)
)
((equal (car tempList) 3)
(setq PtList+ (cons (car StList) PtList+))
(setq PtList- (cons (cadr StList) PtList-))
(setq PtList (cons tempPt PtList))
)
)
)
)
)
((and (> (length PtList) 1) (or (equal (car tempList) 5) (equal (car tempList) 3)))
(setq oPt (cadr PtList))
(setq nPt (car PtList))
(setq tempPt (cadr tempList))
(setq DistX (abs (- (car nPt) (car tempPt))))
(setq DistY (abs (- (cadr nPt) (cadr tempPt))))
(setq DistZ (abs (- (caddr nPt) (caddr tempPt))))
(if (equal (getvar "orthomode") 1)
(setq tempPt
(cond
((and (> DistX DistY) (> DistX DistZ))
(AlignY nPt tempPt)
)
((and (> DistY DistZ) (> DistY DistX))
(AlignX nPt tempPt)
)
((and (> DistZ DistX) (> DistZ DistY))
(AlignZ nPt tempPt)
)
)
)
)
(if (and tempPt (not (equal nPt tempPt 0.0001)))
(progn
(if (= ArSty "Double")
(setq StList (DrawStartArrowHead (last PtList) (nth (- (length PtList) 2) PtList) Dist nil))
(progn
(setq Ang (angle (last PtList) (nth (- (length PtList) 2) PtList)))
(setq StList
(list
(polar (last PtList) (rem (+ Ang (* pi 0.5)) (* pi 2.0)) (* Dist 0.5))
(polar (last PtList) (rem (+ Ang (* pi 1.5)) (* pi 2.0)) (* Dist 0.5))
)
)
)
)
(setq oAng (angle oPt nPt))
(setq oAng+ (rem (+ oAng (* pi 0.5)) (* pi 2.0)))
(setq oAng- (rem (+ oAng (* pi 1.5)) (* pi 2.0)))
(setq oPt+ (polar oPt oAng+ (* Dist 0.5)))
(setq oPt- (polar oPt oAng- (* Dist 0.5)))
(setq nPt+ (polar nPt oAng+ (* Dist 0.5)))
(setq nPt- (polar nPt oAng- (* Dist 0.5)))
(setq cAng (angle nPt tempPt))
(setq cAng+ (rem (+ cAng (* pi 0.5)) (* pi 2.0)))
(setq cAng- (rem (+ cAng (* pi 1.5)) (* pi 2.0)))
(if (equal (car tempList) 5)
(setq tempPt (polar tempPt (rem (+ cAng pi) (* pi 2.0)) (* Dist 2.0)))
)
(setq tempPt+ (polar tempPt cAng+ (* Dist 0.5)))
(setq tempPt- (polar tempPt cAng- (* Dist 0.5)))
(setq ntempPt+ (polar nPt cAng+ (* Dist 0.5)))
(setq ntempPt- (polar nPt cAng- (* Dist 0.5)))
(setq Pt+ (inters oPt+ nPt+ ntempPt+ tempPt+ nil))
(setq Pt- (inters oPt- nPt- ntempPt- tempPt- nil))
(if (and Pt+ Pt-)
(cond
((equal (car tempList) 5)
(redraw)
(if (= ArSty "Double")
(DrawStartArrowHead (last PtList) (nth (- (length PtList) 2) PtList) Dist nil)
(grdraw (car StList) (cadr StList) 1)
)
(setq EndList (DrawEndArrowHead (car PtList) (polar tempPt cAng (* Dist 2.0)) Dist nil))
(setq cnt 0)
(while (< (1+ cnt) (length PtList+))
(grdraw (nth cnt PtList+) (nth (1+ cnt) PtList+) 1)
(grdraw (nth cnt PtList-) (nth (1+ cnt) PtList-) 1)
(setq cnt (1+ cnt))
)
(grvecs
(list
1 (car PtList+) Pt+
1 Pt+ tempPt+
1 tempPt- Pt-
1 Pt- (car PtList-)
)
)
)
((equal (car tempList) 3)
(setq PtList+ (cons Pt+ PtList+))
(setq PtList- (cons Pt- PtList-))
(setq PtList (cons tempPt PtList))
)
)
)
)
)
)
)
)
(if (> (length PtList) 1)
(progn
(setq EndList (DrawEndArrowHead (cadr PtList) (car PtList) Dist nil))
(setq PtList+ (cons (car EndList) PtList+))
(setq PtList- (cons (cadr EndList) PtList-))
(setq EndPtList (DrawEndArrowHead (cadr PtList) (car PtList) Dist T))
(if (= ArSty "Double")
(progn
(setq StPtList (DrawStartArrowHead (last PtList) (nth (- (length PtList) 2) PtList) Dist T))
(setq tempPtList (append StPtList (append (reverse PtList+) (append EndPtList PtList-))))
)
(setq tempPtList (append (reverse PtList+) (append EndPtList PtList-)))
)
(foreach Pt (mapcar '(lambda (x) (trans x 1 0)) tempPtList)
(setq PolyPtList (cons (car Pt) PolyPtList))
(setq PolyPtList (cons (cadr Pt) PolyPtList))
)
(vla-put-Closed (vlax-invoke CurSpc 'AddLightWeightPolyline (reverse PolyPtList)) :vlax-true)
)
)
(redraw)
(pk:end)
(princ)
)










;;;;;;;;;;;;
;TIP1292.LSP:  AW.LSP   Arc Arrow Leader  (c)1997, Yuqun Lian

;;; This routine draws an arc leader constructed with a polyline on the
;;; current layer. The standard dimension arrow is used. You can adjust
;;; its size by changing the value of DIMSCALE or DIMASZ.
;;; Yuqun Lian - SimpleCAD,  http://www.simplecad.com	    3/19/97
;;; ------------------------------------------------------------------------

(defun C:AR7 (/ PT1 PT2 GAMA BETA ARFA ARCLENG RADIOUS TANANGLE ARWLENG AWIDTH SINA COSA TANA A MIDANGLE PT3 ANG)
  (pk:begin "AR7" '("CECOLOR" "CMDECHO" "ORTHOMODE" "AUNITS" "CELTYPE" "PLINEWID" "FILLMODE") T nil)
  (setvar 'cecolor (itoa (if (> *arrow_color* 254) (setq *arrow_color* 1)(setq *arrow_color* (1+ *arrow_color*)))))
   (setq TEMPCMD (getvar "cmdecho"))
   (setq TEMPORTHO (getvar "orthomode"))
   (setq TEMPAUNIT (getvar "aunits"))
   (setq TEMPLT (getvar "celtype"))
   (setq TEMPPLW (getvar "plinewid"))
   (setvar "cmdecho" 0)
   (setvar "celtype" "bylayer")
   (setvar "orthomode" 0)
   (setvar "aunits" 0)

   ; set arrow size
   (setq ARWLENG (* (getvar "dimasz") (getvar "dimscale")))
   (setq AWIDTH (/ ARWLENG 3.))

   (if (setq PT1 (getpoint "\nStart Point: "))
     (progn
        (initget 1)
         (setq PT2 (getpoint PT1 "\nEnd Point: "))
         (princ "\nAngle: ")
         (command "arc" PT1 "e" PT2 "d" pause)
         ;-------calculate start angle and radious of the arc-----
         (setq GAMA (getvar "lastangle"))  ;arc endpoint tan angle
         (setq BETA (angle PT1 PT2))
         (setq ARFA (- BETA GAMA))
         (setq ARCLENG (distance PT1 PT2))
         (setq RADIOUS (/ (* 0.5 ARCLENG) (sin ARFA)))
         (setq TANANGLE (+ ARFA BETA))
         (setq SINA (/ (* 0.5 ARWLENG) RADIOUS))
         (setq COSA (sqrt (- 1 (* SINA SINA))))
         (setq TANA (/ SINA COSA))
         (setq A (atan TANA))
         (setq MIDANGLE (- TANANGLE A))
         (setq PT3 (polar PT1 MIDANGLE ARWLENG))    ;arrow end point
         (command "erase" "l" "")
         ;-----draw pline arc and arrow------------------------------
         (setq ANG (* 57.2958 (+ 3.14159 GAMA)))    ;pline start angle
         (setvar "fillmode" 1)
         (command "pline" PT2 "w" "0" "0" "arc" "d" ANG 
                  PT1 "l" "w" "0" AWIDTH PT3 "w" "0" "0" "")
      ) ;progn
   ) ;if pt1
   (pk:end)
   (princ)
)  ;end AW
;(prompt "\nType AW to draw arc leader")
(princ)