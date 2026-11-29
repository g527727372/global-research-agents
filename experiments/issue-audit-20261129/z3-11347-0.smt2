(declare-datatypes () ((D a b c)))
(assert
  (= ((_ map or)
       (store ((as const (Array D Bool)) false) a true)
       (store ((as const (Array D Bool)) false) b true))
     ((as const (Array D Bool)) true)))
(check-sat)
