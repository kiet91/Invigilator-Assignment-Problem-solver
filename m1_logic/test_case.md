test case 1
i = {i1, i2, i3, i4}
j = {j1, j2}
c = {c1, c2}
atcampus(j1, c1), atcampus(j2, c2)
overlap(j1, j2)
busy(i1, j2)
prefer(i1, c1), prefer(i2, c1), prefer(i3, c2), prefer(i4, c2)
assign(i1, j1), assign(i2, j1), assign(i3, j2), assign(i4, j2)
result = passed

test case 2
i = {i1, i2, i3}
j = {j1, j2}
c = {c1}
atcampus(j1, c1), atcampus(j2, c1)
overlap = none
busy = none
prefer(i1, c1), prefer(i2, c1), prefer(i3, c1)
assign(i1, j1), assign(i2, j1), assign(i1, j2), assign(i3, j2)
result = passed

test case 3
i = {i1, i2, i3}
j = {j1}
c = {c1}
atcampus(j1, c1)
overlap = none
busy = none
prefer(i1, c1), prefer(i2, c1), prefer(i3, c1)
assign(i1, j1), assign(i2, j1), assign(i3, j1)
result = failed

test case 4
i = {i1, i2, i3}
j = {j1}
c = {c1}
atcampus(j1, c1)
overlap = none
busy(i1, j1)
prefer(i1, c1), prefer(i2, c1), prefer(i3, c1)
assign(i1, j1), assign(i2, j1)
result = failed

test case 5
i = {i1, i2, i3, i4}
j = {j1, j2}
c = {c1}
atcampus(j1, c1), atcampus(j2, c1)
overlap(j1, j2)
busy = none
prefer(i1, c1), prefer(i2, c1), prefer(i3, c1), prefer(i4, c1)
assign(i1, j1), assign(i2, j1), assign(i1, j2), assign(i3, j2)
result = failed