let me = unix.id()?
let ok_uid = me.uid == me.euid
let ok_gid = me.gid == me.egid
let ok_supp = me.supplementary.len() > 0
let ok_groups = me.groups.len() > 0
var gsum: Int = 0
for g in me.groups { gsum += g.gid }
let ok_gsum = gsum > 0
print f"uid_euid={ok_uid}"
print f"gid_egid={ok_gid}"
print f"supp={ok_supp}"
print f"groups={ok_groups}"
print f"gsum={ok_gsum}"
let features = unix.cpu_features()
let ftext = features.join(",")
print $ftext
let cwd = fs.cwd()?
let p = path.absolute(p"a/../b/./c")?
let want = fp"{cwd}/b/c"
let ok_rel = p == want
print f"abs_rel={ok_rel}"
let p2 = path.absolute(p"/a/../../b//c/")?
let want2 = p"/b/c"
let ok_abs = p2 == want2
print f"abs_abs={ok_abs}"
let p3 = path.absolute(p"/")?
let want_root = p"/"
let ok_root = p3 == want_root
print f"abs_root={ok_root}"
let p4 = path.absolute(p"//a//b")?
let want_double = p"/a/b"
let ok_double = p4 == want_double
print f"abs_double={ok_double}"
let p5 = path.absolute(p"")?
let ok_empty = p5 == cwd
print f"abs_empty={ok_empty}"
