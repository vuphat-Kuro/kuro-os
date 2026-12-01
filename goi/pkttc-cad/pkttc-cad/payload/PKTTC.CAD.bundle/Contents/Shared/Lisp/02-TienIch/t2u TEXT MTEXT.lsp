;; Chuyen doi TEXT & MTEXT tu TCVN3 sang Unicode giu nguyen kieu chu
(defun _dec->hex ( n )
  (if (< n 16)
    (chr (+ n (if (< n 10) 48 55)))
    (strcat (_dec->hex (/ n 16)) (_dec->hex (rem n 16)))
  )
)

(defun _to-unicode ( s / result uni hex )
  (setq result "")
  (foreach c (vl-string->list s)
    (if (setq uni (cdr (assoc c chr_code)))
      (progn
        (setq hex (_dec->hex uni))
        (while (< (strlen hex) 4) (setq hex (strcat "0" hex)))
        (setq result (strcat result "\\U+" hex)))
      (setq result (strcat result (chr c)))
    )
  )
  result
)

(defun _split-format ( s / pos i ch p )
  (setq i 0 pos 0)
  (while (and (< i (strlen s)) (= (substr s (1+ i) 1) "\\"))
    (setq ch (substr s (1+ i)))
    (if (setq p (vl-string-search ";" ch))
      (setq pos (+ i p 2) i (+ i p 2))
      (setq i (strlen s)))
  )
  (list (substr s 1 pos) (substr s (1+ pos)))
)

(defun _trans-str ( ent / els raw spl format content newtext )
  (setq els (entget ent)
        raw (cdr (assoc 1 els)))
  (if raw
    (progn
      (cond
        ((= (cdr (assoc 0 els)) "MTEXT")
          (setq spl     (_split-format raw)
                format  (car spl)
                content (cadr spl)
                newtext (strcat format (_to-unicode content))))
        (T (setq newtext (_to-unicode raw)))
      )
      (entmod (subst (cons 1 newtext) (assoc 1 els) els))
    )
  )
)

(defun c:t2u ( / chr_code ent ss )
  (pk:begin "T2U" '() T nil)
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
  )
  (if (setq ss (ssget "_:L" '((0 . "TEXT,MTEXT"))))
    (foreach ent (vl-remove-if 'listp (mapcar 'cadr (ssnamex ss)))
      (_trans-str ent)
    )
  )
  (pk:end)
  (princ)
)
(princ)
