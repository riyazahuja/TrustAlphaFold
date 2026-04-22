#!/usr/bin/env pymol
cmd.load("eval/case_studies/low_accuracy_T1043-D1.pdb", "structure1")
cmd.load("data/reference_pdbs/processed/T1043-D1_ref.pdb", "structure2")
hide all
set all_states, off
remove structure1 and not  c. A
remove structure2 and not  c. A
remove not n. CA and not n. C3'
bond structure1 and i.    4, structure1 and i.    5
bond structure1 and i.    5, structure1 and i.    6
bond structure1 and i.    6, structure1 and i.    7
bond structure1 and i.    7, structure1 and i.    8
bond structure1 and i.    8, structure1 and i.    9
bond structure1 and i.    9, structure1 and i.   10
bond structure1 and i.   10, structure1 and i.   17
bond structure1 and i.   17, structure1 and i.   18
bond structure1 and i.   18, structure1 and i.   19
bond structure1 and i.   19, structure1 and i.   20
bond structure1 and i.   20, structure1 and i.   21
bond structure1 and i.   21, structure1 and i.   24
bond structure1 and i.   24, structure1 and i.   25
bond structure1 and i.   25, structure1 and i.   26
bond structure1 and i.   26, structure1 and i.   28
bond structure1 and i.   28, structure1 and i.   31
bond structure1 and i.   31, structure1 and i.   36
bond structure1 and i.   36, structure1 and i.   37
bond structure1 and i.   37, structure1 and i.   38
bond structure1 and i.   38, structure1 and i.   41
bond structure1 and i.   41, structure1 and i.   45
bond structure1 and i.   45, structure1 and i.   46
bond structure1 and i.   46, structure1 and i.   47
bond structure1 and i.   47, structure1 and i.   48
bond structure1 and i.   48, structure1 and i.   49
bond structure1 and i.   49, structure1 and i.   50
bond structure1 and i.   50, structure1 and i.   51
bond structure1 and i.   51, structure1 and i.   52
bond structure1 and i.   52, structure1 and i.   53
bond structure1 and i.   53, structure1 and i.   54
bond structure1 and i.   54, structure1 and i.   55
bond structure1 and i.   55, structure1 and i.   56
bond structure1 and i.   56, structure1 and i.   57
bond structure1 and i.   57, structure1 and i.   58
bond structure1 and i.   58, structure1 and i.   59
bond structure1 and i.   59, structure1 and i.   60
bond structure1 and i.   60, structure1 and i.   61
bond structure1 and i.   61, structure1 and i.   62
bond structure1 and i.   62, structure1 and i.   63
bond structure1 and i.   63, structure1 and i.   64
bond structure1 and i.   64, structure1 and i.   65
bond structure1 and i.   65, structure1 and i.   66
bond structure1 and i.   66, structure1 and i.   67
bond structure1 and i.   67, structure1 and i.   68
bond structure1 and i.   68, structure1 and i.   69
bond structure1 and i.   69, structure1 and i.   70
bond structure1 and i.   70, structure1 and i.   71
bond structure1 and i.   71, structure1 and i.   72
bond structure1 and i.   72, structure1 and i.   73
bond structure1 and i.   73, structure1 and i.   74
bond structure1 and i.   74, structure1 and i.   75
bond structure1 and i.   75, structure1 and i.   76
bond structure1 and i.   76, structure1 and i.   84
bond structure1 and i.   84, structure1 and i.   85
bond structure1 and i.   85, structure1 and i.   86
bond structure1 and i.   86, structure1 and i.   87
bond structure1 and i.   87, structure1 and i.   88
bond structure1 and i.   88, structure1 and i.   89
bond structure1 and i.   89, structure1 and i.   90
bond structure1 and i.   90, structure1 and i.   91
bond structure1 and i.   91, structure1 and i.   92
bond structure1 and i.   92, structure1 and i.   93
bond structure1 and i.   93, structure1 and i.   94
bond structure1 and i.   94, structure1 and i.   95
bond structure1 and i.   95, structure1 and i.   96
bond structure1 and i.   96, structure1 and i.   97
bond structure1 and i.   97, structure1 and i.   98
bond structure1 and i.   98, structure1 and i.   99
bond structure1 and i.   99, structure1 and i.  100
bond structure1 and i.  100, structure1 and i.  101
bond structure1 and i.  101, structure1 and i.  102
bond structure1 and i.  102, structure1 and i.  103
bond structure1 and i.  103, structure1 and i.  104
bond structure1 and i.  104, structure1 and i.  105
bond structure1 and i.  105, structure1 and i.  106
bond structure1 and i.  106, structure1 and i.  107
bond structure1 and i.  107, structure1 and i.  108
bond structure1 and i.  108, structure1 and i.  113
bond structure1 and i.  113, structure1 and i.  115
bond structure1 and i.  115, structure1 and i.  116
bond structure1 and i.  116, structure1 and i.  117
bond structure2 and i. 1997, structure2 and i. 1998
bond structure2 and i. 1998, structure2 and i. 1999
bond structure2 and i. 1999, structure2 and i. 2000
bond structure2 and i. 2000, structure2 and i. 2001
bond structure2 and i. 2001, structure2 and i. 2002
bond structure2 and i. 2002, structure2 and i. 2003
bond structure2 and i. 2003, structure2 and i. 2004
bond structure2 and i. 2004, structure2 and i. 2005
bond structure2 and i. 2005, structure2 and i. 2006
bond structure2 and i. 2006, structure2 and i. 2007
bond structure2 and i. 2007, structure2 and i. 2008
bond structure2 and i. 2008, structure2 and i. 2009
bond structure2 and i. 2009, structure2 and i. 2010
bond structure2 and i. 2010, structure2 and i. 2011
bond structure2 and i. 2011, structure2 and i. 2012
bond structure2 and i. 2012, structure2 and i. 2013
bond structure2 and i. 2013, structure2 and i. 2014
bond structure2 and i. 2014, structure2 and i. 2015
bond structure2 and i. 2015, structure2 and i. 2016
bond structure2 and i. 2016, structure2 and i. 2017
bond structure2 and i. 2017, structure2 and i. 2018
bond structure2 and i. 2018, structure2 and i. 2019
bond structure2 and i. 2019, structure2 and i. 2020
bond structure2 and i. 2020, structure2 and i. 2021
bond structure2 and i. 2021, structure2 and i. 2035
bond structure2 and i. 2035, structure2 and i. 2043
bond structure2 and i. 2043, structure2 and i. 2044
bond structure2 and i. 2044, structure2 and i. 2045
bond structure2 and i. 2045, structure2 and i. 2046
bond structure2 and i. 2046, structure2 and i. 2047
bond structure2 and i. 2047, structure2 and i. 2048
bond structure2 and i. 2048, structure2 and i. 2052
bond structure2 and i. 2052, structure2 and i. 2053
bond structure2 and i. 2053, structure2 and i. 2054
bond structure2 and i. 2054, structure2 and i. 2055
bond structure2 and i. 2055, structure2 and i. 2056
bond structure2 and i. 2056, structure2 and i. 2057
bond structure2 and i. 2057, structure2 and i. 2058
bond structure2 and i. 2058, structure2 and i. 2059
bond structure2 and i. 2059, structure2 and i. 2060
bond structure2 and i. 2060, structure2 and i. 2061
bond structure2 and i. 2061, structure2 and i. 2062
bond structure2 and i. 2062, structure2 and i. 2063
bond structure2 and i. 2063, structure2 and i. 2064
bond structure2 and i. 2064, structure2 and i. 2065
bond structure2 and i. 2065, structure2 and i. 2066
bond structure2 and i. 2066, structure2 and i. 2067
bond structure2 and i. 2067, structure2 and i. 2068
bond structure2 and i. 2068, structure2 and i. 2069
bond structure2 and i. 2069, structure2 and i. 2070
bond structure2 and i. 2070, structure2 and i. 2071
bond structure2 and i. 2071, structure2 and i. 2072
bond structure2 and i. 2072, structure2 and i. 2078
bond structure2 and i. 2078, structure2 and i. 2079
bond structure2 and i. 2079, structure2 and i. 2080
bond structure2 and i. 2080, structure2 and i. 2081
bond structure2 and i. 2081, structure2 and i. 2082
bond structure2 and i. 2082, structure2 and i. 2083
bond structure2 and i. 2083, structure2 and i. 2084
bond structure2 and i. 2084, structure2 and i. 2085
bond structure2 and i. 2085, structure2 and i. 2106
bond structure2 and i. 2106, structure2 and i. 2107
bond structure2 and i. 2107, structure2 and i. 2115
bond structure2 and i. 2115, structure2 and i. 2116
bond structure2 and i. 2116, structure2 and i. 2118
bond structure2 and i. 2118, structure2 and i. 2119
bond structure2 and i. 2119, structure2 and i. 2120
bond structure2 and i. 2120, structure2 and i. 2121
bond structure2 and i. 2121, structure2 and i. 2122
bond structure2 and i. 2122, structure2 and i. 2124
bond structure2 and i. 2124, structure2 and i. 2125
bond structure2 and i. 2125, structure2 and i. 2128
bond structure2 and i. 2128, structure2 and i. 2129
bond structure2 and i. 2129, structure2 and i. 2131
bond structure2 and i. 2131, structure2 and i. 2132
bond structure2 and i. 2132, structure2 and i. 2133
bond structure2 and i. 2133, structure2 and i. 2134
bond structure2 and i. 2134, structure2 and i. 2137
bond structure2 and i. 2137, structure2 and i. 2139
bond structure2 and i. 2139, structure2 and i. 2140
bond structure2 and i. 2140, structure2 and i. 2141
show stick, structure1 and c. A and ( i.    4 or i.    5 or i.    6 or i.    7 or i.    8 or i.    9 or i.   10 or i.   17 or i.   18 or i.   19 or i.   20 or i.   21 or i.   24 or i.   25 or i.   26 or i.   28 or i.   31 or i.   36 or i.   37 or i.   38 or i.   41 or i.   45 or i.   46 or i.   47 or i.   48 or i.   49 or i.   50 or i.   51 or i.   52 or i.   53 or i.   54 or i.   55 or i.   56 or i.   57 or i.   58 or i.   59 or i.   60 or i.   61 or i.   62 or i.   63 or i.   64 or i.   65 or i.   66 or i.   67 or i.   68 or i.   69 or i.   70 or i.   71 or i.   72 or i.   73 or i.   74 or i.   75 or i.   76 or i.   84 or i.   85 or i.   86 or i.   87 or i.   88 or i.   89 or i.   90 or i.   91 or i.   92 or i.   93 or i.   94 or i.   95 or i.   96 or i.   97 or i.   98 or i.   99 or i.  100 or i.  101 or i.  102 or i.  103 or i.  104 or i.  105 or i.  106 or i.  107 or i.  108 or i.  113 or i.  115 or i.  116 or i.  117)
show stick, structure2 and c. A and ( i. 1997 or i. 1998 or i. 1999 or i. 2000 or i. 2001 or i. 2002 or i. 2003 or i. 2004 or i. 2005 or i. 2006 or i. 2007 or i. 2008 or i. 2009 or i. 2010 or i. 2011 or i. 2012 or i. 2013 or i. 2014 or i. 2015 or i. 2016 or i. 2017 or i. 2018 or i. 2019 or i. 2020 or i. 2021 or i. 2035 or i. 2043 or i. 2044 or i. 2045 or i. 2046 or i. 2047 or i. 2048 or i. 2052 or i. 2053 or i. 2054 or i. 2055 or i. 2056 or i. 2057 or i. 2058 or i. 2059 or i. 2060 or i. 2061 or i. 2062 or i. 2063 or i. 2064 or i. 2065 or i. 2066 or i. 2067 or i. 2068 or i. 2069 or i. 2070 or i. 2071 or i. 2072 or i. 2078 or i. 2079 or i. 2080 or i. 2081 or i. 2082 or i. 2083 or i. 2084 or i. 2085 or i. 2106 or i. 2107 or i. 2115 or i. 2116 or i. 2118 or i. 2119 or i. 2120 or i. 2121 or i. 2122 or i. 2124 or i. 2125 or i. 2128 or i. 2129 or i. 2131 or i. 2132 or i. 2133 or i. 2134 or i. 2137 or i. 2139 or i. 2140 or i. 2141)
color blue, structure1
color red, structure2
set ribbon_width, 6
set stick_radius, 0.3
set sphere_scale, 0.25
set ray_shadow, 0
bg_color white
set transparency=0.2
zoom polymer and ((structure1 and c. A) or (structure2 and c. A))

