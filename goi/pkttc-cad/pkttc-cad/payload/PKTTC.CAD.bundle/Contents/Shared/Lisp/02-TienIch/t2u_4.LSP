(defun c:t2u2 ( / chr_code ent ss _dec->hex _trans_str _re->list )
  (pk:begin "T2U2" '() T nil)
  (setq chr_code
    (mapcar 'cons
      '(181 184 182 183 185 168 187 190 188 189 198 169 199 202 200 201 203 204 208 206 207 209 170 210 213 211 212 214
        215 221 216 220 222 223 227 225 226 228 171 229 232 230 231 233 172 234 237 235 236 238 174 239 243 241 242 244
        173 245 248 246 247 249 250 253 251 252 254 181 184 182 183 185 161 187 190 188 189 198 162 199 202 200 201 203
        204 208 206 207 209 163 210 213 211 212 214 215 221 216 220 222 223 227 225 226 228 164 229 232 230 231 233 165
        234 237 235 236 238 167 239 243 241 242 244 166 245 248 246 247 249 250 253 251 252 254)
      '(224 225 7843 227 7841 259 7857 7855 7859 7861 7863 226 7847 7845 7849 7851 7853 232 233 7867 7869 7865 234 7873
        7871 7875 7877 7879 236 237 7881 297 7883 242 243 7887 245 7885 244 7891 7889 7893 7895 7897 417 7901 7899 7903
        7905 7907 273 249 250 7911 361 7909 432 7915 7913 7917 7919 7921 7923 253 7927 7929 7925 192 193 7842 195 7840
        258 7856 7854 7858 7860 7862 194 7846 7844 7848 7850 7852 200 201 7866 7868 7864 202 7872 7870 7874 7876 7878
        204 205 7880 296 7882 210 211 7886 213 7884 212 7890 7888 7892 7894 7896 416 7900 7898 7902 7904 7906 272 217
        218 7910 360 7908 431 7914 7912 7916 7918 7920 7922 221 7926 7928 7924)
    )
    _dec->hex (lambda ( n )
      (if (< n 16)
        (chr (+ n (if (< n 10) 48 55)))
        (strcat (_dec->hex (/ n 16)) (_dec->hex (rem n 16)))
      )
    )
    _trans_str (lambda ( ent lib / els str )
      (setq str (apply 'strcat
        (mapcar '(lambda ( x / s )
                   (strcat (vl-list->string '(92 85 43))
                           (cond ((eq 4 (strlen (setq s (_dec->hex x)))) s)
                                 (t (while (< (strlen s) 4) (setq s (strcat (chr 48) s)))))))
                (mapcar '(lambda ( s / a ) (cond ((setq a (assoc s lib)) (cdr a)) (s)))
                        (_re->list (vl-string->list (cdr (assoc 1 (setq els (entget ent))))))))))
      (entmod (subst (cons 1 str) (assoc 1 els) els))
    )
    _re->list (lambda ( lst / ls1 ls2 nlst p _h2n )
      (setq _h2n (lambda ( h / i j r x c )
                   (setq i 0 r 0 h (strcase h) j (strlen h))
                   (repeat j
                     (if (setq x (cond ((< (setq c (ascii (substr h (setq i (1+ i))))) 48) nil)
                                       ((< c 58) (- c 48))
                                       ((< c 65) nil)
                                       ((< c 71) (- c 55))))
                       (setq r (+ r (* (expt 16 (- j i)) x))))
                   )
                   r))
      (while (setq p (vl-position 92 lst))
        (setq ls1 nil ls2 nil)
        (repeat p (setq ls1 (append ls1 (list (car lst))) lst (cdr lst)))
        (repeat 7 (setq ls2 (append ls2 (list (car lst))) lst (cdr lst)))
        (setq nlst (append nlst ls1 (list ls2)))
      )
      (mapcar '(lambda ( x ) (if (listp x) (_h2n (vl-list->string (cdddr x))) x)) (append nlst lst))
    )
  )
  (if (setq ss (ssget '((0 . "TEXT"))))
    (while (and (setq ent (ssname ss 0)) (ssdel ent ss))
      (_trans_str ent chr_code)
    )
  )
  (pk:end)
  (princ)
)
(princ)
