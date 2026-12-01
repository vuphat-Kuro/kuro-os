;; free lisp from cadviet.com
;;; this lisp was downloaded from https://www.cadviet.com/forum/topic/47459-%C4%91%C3%A3-xong-lisp-th%C3%AAm-%C4%91%E1%BB%89nh-cho-pl/
(defun c:vtx1 ( / ans ) ;main
(vl-load-com)
(pk:begin "VTX1" '("OSMODE" "CMDECHO") T nil)
(initget "t b T B")
(setq ans (getkword "Th\U+00EAm hay b\U+1EDBt vertex ? [T/B] <T>: "))
(cond ((or (= ans "t") (= ans "T") (not ans)) (addvtx))
      (T (delvtx))
)
(pk:end)
(princ)
)

(defun addvtx	(/    err  AcDoc     pl	  ob   pk   pa	 ap   typ  org
	 ucs  ocs  pt	sp   ep	  co   no   p1	 p2   pt   ce
	 a1   a2   bu	pw   wi	  nw
	) 
 (setq AcDoc (pk:get-actdoc) os (getvar "osmode"))  

 (while 
(or(initget "u")
(setq pl (entsel "\nCh\U+1ECDn ph\U+00E2n \U+0111o\U+1EA1n mu\U+1ED1n add th\U+00EAm vertex : ")))	 
(cond  ((or(= pl "u")(= pl "U"))(vl-cmdf "undo" "back"))	
	   (T 
			(setq ob (vlax-ename->vla-object (car pl)))
			(setq typ (vla-get-Objectname ob))    
			(if	(or (= typ "AcDbPolyline")
				(and (member typ '("AcDb2dPolyline" "AcDb3dPolyline"))
				(= 0 (vla-get-Type ob))
				)
				)
				(progn
					(vl-cmdf "undo" "mark")
						(setq pk
						(if (= typ "AcDb3dPolyline")
							(trans (osnap (cadr pl) "_nea") 1 0)
							(vlax-curve-getClosestPointToProjection
							ob
	   (trans (cadr pl) 1 0)
	   (mapcar '-
		   (trans (getvar "VIEWDIR") 1 0)
		   (trans '(0 0 0) 1 0)
	   )
	 )
       )
)
(setq ap (/ (* (getvar "APERTURE")
	       (getvar "VIEWSIZE")
	    )
	    (cadr (getvar "SCREENSIZE"))
	 )
)
(if (= typ "AcDbPolyline")
  (setq co (split-list (vlax-get ob 'Coordinates) 2))
  (setq co (split-list (vlax-get ob 'Coordinates) 3))
)
(cond
  ((equal pk (vlax-curve-getStartPoint ob) ap)
   (setq pa 0)
   (if (= (vla-get-Closed ob) :vlax-false)
     (setq sp (vlax-curve-getStartPoint ob)
	   ep nil
     )
     (setq ep nil
	   sp nil
     )
   )
  )
  ((equal pk (vlax-curve-getEndPoint ob) ap)
   (setq pa (1- (length co)))
   (if (= (vla-get-Closed ob) :vlax-false)
     (setq ep (vlax-curve-getEndPoint ob)
	   sp nil
     )
     (setq ep nil
	   sp nil
     )
   )
  )
  (T
   (setq pa (atoi (rtos (vlax-curve-getParamAtPoint ob pk) 2))
	 ep nil
	 sp nil
   )
  )
)
(if (and (/= typ "AcDb3dPolyline")
	 (or
	   (not	(equal (trans '(0 0 1) 1 0 T)
		       (setq no (vlax-get ob 'Normal))
		       1e-9
		)
	   )
	   (and	(= typ "AcDbPolyline")
		(/= 0 (vla-get-Elevation ob))
	   )
	   (and (= typ "AcDb2dPolyline") (/= 0 (caddar co)))
	 )
    )
  (progn
    (setq ucs (vla-add
		(vla-get-UserCoordinateSystems AcDoc)
		(vlax-3d-point (setq org (getvar "UCSORG")))
		(vlax-3d-point (mapcar '+ org (getvar "UCSXDIR")))
		(vlax-3d-point (mapcar '+ org (getvar "UCSYDIR")))
		"addvtxUCS"
	      )
	  ocs (vla-add
		(vla-get-UserCoordinateSystems AcDoc)
		(vlax-3d-Point
		  (setq org (vlax-curve-getStartPoint ob))
		)
		(vlax-3d-Point
		  (mapcar '+ org (trans '(1 0 0) no 0))
		)
		(vlax-3d-Point
		  (mapcar '+ org (trans '(0 1 0) no 0))
		)
		"addvtxOCS"
	      )
    )
    (vla-put-activeUCS AcDoc ocs)
  )
)
(if (setq
      pt
       (getpoint (trans (vlax-curve-getPointAtParam ob pa) 0 1)
		 "\nPick \U+0111i\U+1EC3m th\U+00EAm vertex : "
       )
    )
  (progn
    (and ep (setq pa (- (length co) 2)))
    (if	(/= typ "AcDb3dPolyline")
      (progn
	(setq p1 (trans (vlax-curve-getPointAtParam ob pa) 0 no)
	      pt (trans pt 1 no)
	      p2 (trans	(vlax-curve-getPointAtParam ob (1+ pa))
			0
			no
		 )
	)
	(cond
	  ((and ep (/= 0 (vla-getBulge ob pa)))
	   ((lambda (a)
	      (setq
		bu
		 (list (cons (1+ (fix pa)) (/ (sin a) (cos a))))
	      )
	    )
	     (/
	       (- (angle p2 pt)
		  (+ (angle p2 p1)
		     (* 2 (atan (vla-getBulge ob pa)))
		     pi
		  )
	       )
	       2.0
	     )
	   )
	  )
	  ((and sp (/= 0 (vla-getBulge ob pa)))
	   ((lambda (a)
	      (setq
		bu (list (cons 0 (/ (sin a) (cos a))))
	      )
	    )
	     (/
	       (- (+ (angle p1 p2)
		     (* -2 (atan (vla-getBulge ob pa)))
		     pi
		  )
		  (angle p1 pt)
	       )
	       2.0
	     )
	   )
	  )
	  (T
	   (setq
	     ce	((lambda (mid1 mid2)
		   (inters mid1
			   (polar mid1
				  (+ (angle p1 pt) (/ pi 2))
				  1.0
			   )
			   mid2
			   (polar mid2
				  (+ (angle pt p2) (/ pi 2))
				  1.0
			   )
			   nil
		   )
		 )
		  (mapcar '(lambda (x1 x2) (/ (+ x1 x2) 2.0))
			  p1
			  pt
		  )
		  (mapcar '(lambda (x1 x2) (/ (+ x1 x2) 2.0))
			  pt
			  p2
		  )
		)
	   )
	   (if (or (= 0 (vla-getBulge ob pa)) (null ce))
	     (setq a1 0.0
		   a2 0.0
	     )
	     (if (< pi
		    (ang<2pi (- (angle pt p2) (angle p1 pt)))
		    (* 2 pi)
		 )
	       (setq a1	(- (ang<2pi (- (angle ce p1) (angle ce pt)))
			)
		     a2	(- (ang<2pi (- (angle ce pt) (angle ce p2)))
			)
	       )
	       (setq a1	(ang<2pi (- (angle ce pt) (angle ce p1)))
		     a2	(ang<2pi (- (angle ce p2) (angle ce pt)))
	       )
	     )
	   )
	   (setq bu
		  (list	(cons pa (/ (sin (/ a1 4.0)) (cos (/ a1 4.0))))
			(cons (1+ (fix pa))
			      (/ (sin (/ a2 4.0)) (cos (/ a2 4.0)))
			)
		  )
	   )
	  )
	)
	(vla-getWidth ob pa 'sw 'ew)
	(cond
	  ((equal pk (vlax-curve-getStartPoint ob) ap)
	   (setq
	     pw	(+ sw
		   (/ (* (distance p1 pt) (- ew sw))
		      (+ (distance pt p1) (distance p1 p2))
		   )
		)
	   )
	  )
	  ((equal pk (vlax-curve-getEndPoint ob) ap)
	   (setq
	     pw	(+ sw
		   (/ (* (distance p1 p2) (- ew sw))
		      (+ (distance pt p2) (distance p1 p2))
		   )
		)
	   )
	  )
	  (T
	   (setq
	     pw	(+ sw
		   (/ (* (distance p1 pt) (- ew sw))
		      (+ (distance p1 pt) (distance pt p2))
		   )
		)
	   )
	  )
	)
	(setq wi (list (list pa sw pw) (list (1+ pa) pw ew))
	      nw (1+ pa)
	)
	(repeat	(- (fix (vlax-curve-getEndParam ob)) (1+ pa))
	  (vla-getWidth ob nw 'sw 'ew)
	  (setq wi (cons (list (setq nw (1+ nw)) sw ew) wi))
	)
      )
    )
    (cond
      ((= typ "AcDbPolyline")
       (setq pt (list (car pt) (cadr pt)))
      )
      ((= typ "AcDb3dPolyline") (setq pt (trans pt 1 0)))
    )
    (or sp (setq pa (1+ pa)))
    (cond
      (sp (setq co (cons pt co)))
      (ep (setq co (append co (list pt))))
      (T
       (setq co	(append	(sublist co 0 pa)
			(cons pt (sublist co pa nil))
		)
       )
      )
    )
    (or
      (= typ "AcDb3dPolyline")
      (while (<= (setq pa (1+ pa)) (vlax-curve-getEndParam ob))
	(setq bu (cons (cons pa (vla-getBulge ob (1- pa))) bu))
      )
    )
    (vlax-put ob 'Coordinates (apply 'append co))
    (or	(= typ "AcDb3dPolyline")
	(and
	  (mapcar '(lambda (x) (vla-setBulge ob (car x) (cdr x)))
		  bu
	  )
	  (mapcar '(lambda (x)
		     (vla-setWidth ob (car x) (cadr x) (caddr x))
		   )
		  wi
	  )
	)
    )
    (and ucs (vla-put-activeUCS AcDoc ucs))
    (vla-EndUndoMark AcDoc)
  )
)
     )
     (progn	 
(princ "\n[PKTTC VTX1] Chon sai doi tuong!")
     ) 
   );end if check type
);end T
);end cond

 );end while
   (and ocs (vla-delete ocs) (setq ocs nil))
 ;; error managed by pk:begin  
 (princ)
)

(defun DelVtx	(/ err os pt ent typ plst par blst n wlst)
 (vl-load-com)
 (setq os (getvar "OSMODE"))
 (setvar "OSMODE" 1)		
 (while 
(or (initget "u")
(setq pt
	(getpoint
	  "\nCh\U+1ECDn vertex c\U+1EA7n x\U+00F3a :"
	)
 ))
(cond  ((or(= pt "u")(= pt "U"))(vl-cmdf "undo" "back"))
(T
  (if	(and
  (setq	ent (ssget pt
		   '((-4 . "<OR")
		     (0 . "LWPOLYLINE")
		     (-4 . "<AND")
		     (0 . "POLYLINE")
		     (-4 . "<NOT")
		     (-4 . "&")
		     (70 . 118)
		     (-4 . "NOT>")
		     (-4 . "AND>")
		     (-4 . "OR>")
		    )
	    )
  )
  (setq ent (vlax-ename->vla-object (ssname ent 0)))
  (setq typ (vla-get-ObjectName ent))
)
     (if
(and
  (setq	plst (if (= typ "AcDbPolyline")
	       (split-list (vlax-get ent 'Coordinates) 2)
	       (split-list (vlax-get ent 'Coordinates) 3)
	     )
  )
  (< 2 (length plst))
)
 (progn
   (vl-cmdf "undo" "mark")	   
   (setq pt   (trans pt 1 0)
	 par  (cond
		((equal pt (vlax-curve-getStartPoint ent) 1e-9)
		 0
		)
		((equal pt (vlax-curve-getEndPoint ent) 1e-9)
		 (1- (length plst))
		)
		(T
		 (atoi (rtos (vlax-curve-getParamAtPoint ent pt) 2)
		 )
		)
	      )
	 blst nil
	 wlst nil
	 n    0
   )
   (if (/= typ "AcDb3dPolyline")
     (progn
       (repeat (length plst)
	 (if (/= n par)
	   (setq
	     blst
	      (cons (cons (length blst) (vla-getBulge ent n))
		    blst
	      )
	   )
	 )
	 (setq n (1+ n))
       )
       (if (/= 0 par)
	 (progn
	   (vla-getWidth ent (1- par) 'swid1 'ewid1)
	   (vla-getWidth ent par 'swid2 'ewid2)
	   (setq wlst (cons (list (1- par) swid1 ewid2) wlst))
	 )
       )
       (repeat
	 (- (setq n (1- (fix (vlax-curve-getEndParam ent))))
	    par
	 )
	  (vla-getWidth ent n 'swid 'ewid)
	  (setq
	    wlst (cons (list (setq n (1- n)) swid ewid) wlst)
	  )
       )
     )
   )
   (vlax-put ent
	     'Coordinates
	     (apply 'append (vl-remove (nth par plst) plst))
   )
   (or (= typ "AcDb3dPolyline")
       (and
	 (mapcar '(lambda (x) (vla-setBulge ent (car x) (cdr x)))
		 blst
	 )
	 (mapcar '(lambda (x)
		    (vla-setWidth ent (car x) (cadr x) (caddr x))
		  )
		 wlst
	 )
       )
   )
   (vla-EndUndoMark
     (vla-get-ActiveDocument (vlax-get-acad-object))
   )
 )
 (progn
   (alert "\nKh\U+00F4ng th\U+1EC3 x\U+00F3a \U+0111\U+01B0\U+1EE3c, Pline n\U+00E0y ch\U+1EC9 c\U+00F3 1 ph\U+00E2n \U+0111o\U+1EA1n!")
   (exit)
 )
     )
     (progn
(princ "\n[PKTTC VTX1] Chon sai doi tuong!")
     )
   )
);endT
);end cond
 )
 (setvar "OSMODE" os)
 ;; error managed by pk:begin
 (princ)
)

;;; SUBLIST Return a sub-list
;;;
;;; Arguments
;;; lst : a list
;;; start : start index for the sub-list (first item = 0)
;;; leng : sub-list length (or nil)
;;;
;;; Examples :
;;; (sublist '(1 2 3 4 5 6) 2 2) -> (3 4)
;;; (sublist '(1 2 3 4 5 6) 2 nil) -> (3 4 5 6)

(defun sublist (lst start leng / n r)
 (if (or (not leng) (< (- (length lst) start) leng))
   (setq leng (- (length lst) start))
 )
 (setq n (+ start leng))
 (repeat leng
   (setq r (cons (nth (setq n (1- n)) lst) r))
 )
)

;; SPLIT-LIST Split a list into sub-lists
;; Arguments
;; - lst : the list to be splited
;; - num : an integer, the number of items of sub-lists
;; Examples :
;; (split-list '(1 2 3 4 5 6 7 8) 2) -> ((1 2) (3 4) (5 6) (7 8))
;; (split-list '(1 2 3 4 5 6 7 8) 3) -> ((1 2 3) (4 5 6) (7 8))

(defun split-list (lst n)
 (if lst
   (cons (sublist lst 0 n)
  (split-list (sublist lst n nil) n)
   )
 )
)

;;; ANG<2PI
;; Transform any angle (in radians) into its equivalent between 0 and 2*pi

(defun ang<2pi (ang)
 (if (and (<= 0 ang) (< ang (* 2 pi)))
   ang
   (ang<2pi (rem (+ ang (* 2 pi)) (* 2 pi)))
 )
)


(defun err (msg)
   (if	(or
  (= msg "Function cancelled")
  (= msg "quit / exit abort")
)
     (princ)
     (princ (strcat "\nError: " msg))
   )
   (vla-EndUndoMark
     (vla-get-ActiveDocument (vlax-get-acad-object))
   )
   (setvar "OSMODE" os)
   (setq *error* m:err
  m:err	nil
   )
 )



;;---------------------=={ Add LWPolyline Vertex }==--------------------;;
;;                                                                      ;;
;;  Adds a new vertex to an LWPolyline at a point specified by the      ;;
;;  user; compatible with LWPolylines at any orientation, with varying  ;;
;;  width and arc segments.                                             ;;
;;----------------------------------------------------------------------;;
;;  Author:  Lee Mac, Copyright © 2012  -  www.lee-mac.com              ;;
;;----------------------------------------------------------------------;;
;;  Version 1.0    -    2012-12-17                                      ;;
;;                                                                      ;;
;;  - First release.                                                    ;;
;;----------------------------------------------------------------------;;
;;  Version 1.1    -    2022-08-29                                      ;;
;;                                                                      ;;
;;  - Fixed bug where adding a vertex to the final arc segment of a     ;;
;;    closed polyline caused the final segment to become linear.        ;;
;;----------------------------------------------------------------------;;

(defun c:vtx ( / *error* a b e h l n p r v w x z )

    (defun *error* ( msg )
        (LM:endundo (LM:acdoc))
        (if (not (wcmatch (strcase msg t) "*break,*cancel*,*exit*"))
            (princ (strcat "\nError: " msg))
        )
        (princ)
    )
    
    (while
        (progn (setq p (getpoint "\nSpecify point for new vertex: "))
            (cond
                (   (null p)
                    nil
                )
                (   (null (setq e (nentselp p)))
                    (princ "\nThe specified point does not lie on a polyline.")
                )
                (   (= 4 (length e))
                    (princ "\nThis program is not compatible with nested objects.")
                )
                (   (/= "LWPOLYLINE" (cdr (assoc 0 (entget (setq e (car e))))))
                    (princ "\nThe specified point does not lie on a polyline.")
                )
            )
        )
    )
    (if (and p e
            (setq p (vlax-curve-getclosestpointto e (trans p 1 0))
                  n (vlax-curve-getparamatpoint e p)
            )
        )
        (if (not (equal n (fix n) 1e-8))
            (progn
                (setq e (entget e)
                      h (reverse (member (assoc 39 e) (reverse e)))
                      v (assoc 90 h)
                      l (LM:LWVertices e)
                      z (assoc 210 e)
                )
                (repeat (fix n)
                    (setq a (cons (car l) a)
                          l (cdr l)
                    )
                )
                (setq x (car l)
                      r (- n (fix n))
                      w (cdr (assoc 40 x))
                      w (+ w (* r (- (cdr (assoc 41 x)) w)))
                      b (atan (cdr (assoc 42 x)))
                )
                (LM:startundo (LM:acdoc))
                (entmod
                    (append
                        (subst (cons 90 (1+ (cdr v))) v h)
                        (apply 'append (reverse a))
                        (list
                            (assoc 10 x)
                            (assoc 40 x)
                            (cons  41 w)
                            (cons  42 (tan (* r b)))
                            (cons  10 (trans p 0 (cdr z)))
                            (cons  40 w)
                            (assoc 41 x)
                            (cons  42 (tan (* (- 1.0 r) b)))
                        )
                        (apply 'append (cdr l))
                        (list z)
                    )
                )
                (LM:endundo (LM:acdoc))
            )
        )
    )
    (princ)
)

;; Tangent  -  Lee Mac
;; Args: x - real

(defun tan ( x )
    (if (not (equal 0.0 (cos x) 1e-10))
        (/ (sin x) (cos x))
    )
)

;; LW Vertices  -  Lee Mac
;; Returns a list of lists in which each sublist describes
;; the position, starting width, ending width and bulge of the
;; vertex of a supplied LWPolyline

(defun LM:LWVertices ( e )
    (if (setq e (member (assoc 10 e) e))
        (cons
            (list
                (assoc 10 e)
                (assoc 40 e)
                (assoc 41 e)
                (assoc 42 e)
            )
            (LM:LWVertices (cdr e))
        )
    )
)

;; Start Undo  -  Lee Mac
;; Opens an Undo Group.

(defun LM:startundo ( doc )
    (LM:endundo doc)
    (vla-startundomark doc)
)

;; End Undo  -  Lee Mac
;; Closes an Undo Group.

(defun LM:endundo ( doc )
    (while (= 8 (logand 8 (getvar 'undoctl)))
        (vla-endundomark doc)
    )
)

;; Active Document  -  Lee Mac
;; Returns the VLA Active Document Object

(defun LM:acdoc nil
    (eval (list 'defun 'LM:acdoc 'nil (vla-get-activedocument (vlax-get-acad-object))))
    (LM:acdoc)
)

;;----------------------------------------------------------------------;;

(vl-load-com)
(princ
    (strcat
        "\n:: AddLWPolylineVertex.lsp | Version 1.1 | \\U+00A9 Lee Mac "
        ((lambda ( y ) (if (= y (menucmd "m=$(edtime,0,yyyy)")) y (strcat y "-" (menucmd "m=$(edtime,0,yyyy)")))) "2012")
        " www.lee-mac.com ::"
        "\n:: Type \"apv\" to Invoke ::"
    )
)
(princ)

;;----------------------------------------------------------------------;;
;;                             End of File                              ;;
;;----------------------------------------------------------------------;;