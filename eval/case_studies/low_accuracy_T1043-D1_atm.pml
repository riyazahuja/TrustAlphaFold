#!/usr/bin/env pymol
cmd.load("eval/case_studies/low_accuracy_T1043-D1.pdb", "structure1")
cmd.load("data/reference_pdbs/processed/T1043-D1_ref.pdb", "structure2")
hide all
set all_states, off
show cartoon, structure1 and c. A and ( i.    4 or i.    5 or i.    6 or i.    7 or i.    8 or i.    9 or i.   10 or i.   17 or i.   18 or i.   19 or i.   20 or i.   21 or i.   24 or i.   25 or i.   26 or i.   28 or i.   31 or i.   36 or i.   37 or i.   38 or i.   41 or i.   45 or i.   46 or i.   47 or i.   48 or i.   49 or i.   50 or i.   51 or i.   52 or i.   53 or i.   54 or i.   55 or i.   56 or i.   57 or i.   58 or i.   59 or i.   60 or i.   61 or i.   62 or i.   63 or i.   64 or i.   65 or i.   66 or i.   67 or i.   68 or i.   69 or i.   70 or i.   71 or i.   72 or i.   73 or i.   74 or i.   75 or i.   76 or i.   84 or i.   85 or i.   86 or i.   87 or i.   88 or i.   89 or i.   90 or i.   91 or i.   92 or i.   93 or i.   94 or i.   95 or i.   96 or i.   97 or i.   98 or i.   99 or i.  100 or i.  101 or i.  102 or i.  103 or i.  104 or i.  105 or i.  106 or i.  107 or i.  108 or i.  113 or i.  115 or i.  116 or i.  117)
show cartoon, structure2 and c. A and ( i. 1997 or i. 1998 or i. 1999 or i. 2000 or i. 2001 or i. 2002 or i. 2003 or i. 2004 or i. 2005 or i. 2006 or i. 2007 or i. 2008 or i. 2009 or i. 2010 or i. 2011 or i. 2012 or i. 2013 or i. 2014 or i. 2015 or i. 2016 or i. 2017 or i. 2018 or i. 2019 or i. 2020 or i. 2021 or i. 2035 or i. 2043 or i. 2044 or i. 2045 or i. 2046 or i. 2047 or i. 2048 or i. 2052 or i. 2053 or i. 2054 or i. 2055 or i. 2056 or i. 2057 or i. 2058 or i. 2059 or i. 2060 or i. 2061 or i. 2062 or i. 2063 or i. 2064 or i. 2065 or i. 2066 or i. 2067 or i. 2068 or i. 2069 or i. 2070 or i. 2071 or i. 2072 or i. 2078 or i. 2079 or i. 2080 or i. 2081 or i. 2082 or i. 2083 or i. 2084 or i. 2085 or i. 2106 or i. 2107 or i. 2115 or i. 2116 or i. 2118 or i. 2119 or i. 2120 or i. 2121 or i. 2122 or i. 2124 or i. 2125 or i. 2128 or i. 2129 or i. 2131 or i. 2132 or i. 2133 or i. 2134 or i. 2137 or i. 2139 or i. 2140 or i. 2141)
color blue, structure1
color red, structure2
set ribbon_width, 6
set stick_radius, 0.3
set sphere_scale, 0.25
set ray_shadow, 0
bg_color white
set transparency=0.2
zoom polymer and ((structure1 and c. A) or (structure2 and c. A))

