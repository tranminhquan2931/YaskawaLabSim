// kinematics.h - Dong hoc thuan robot MotoMINI (muc 4.2.6)
// Kich thuoc (mm): D1 = 103 (do cao truc L), A1 = 20 (lech truc L so voi truc S),
//                  A2 = 165 (tay duoi L -> U), D4 = 165 (tay tren U -> tam co tay), D6 = 40 (co tay -> mat bich)
// Tu the 0: tay duoi thang dung, tay tren nam ngang huong +X. Huong theo quy uoc Yaskawa:
//   R = Rz(Rz) * Ry(Ry) * Rx(Rx)  (xoay quanh truc CO DINH X roi Y roi Z).
#pragma once
#include <array>

namespace Kinematics {

constexpr double D1 = 103.0, A1 = 20.0, A2 = 165.0, D4 = 165.0, D6 = 40.0;

using Mat4 = std::array<std::array<double, 4>, 4>;

Mat4 identity();
Mat4 mul(const Mat4 &a, const Mat4 &b);
Mat4 rotX(double deg);
Mat4 rotY(double deg);
Mat4 rotZ(double deg);
Mat4 trans(double x, double y, double z);

// q: S L U R B T (do). toolLength: chieu dai dung cu theo truc Z mat bich (mm), 0 = mat bich.
// Tra ve ma tran 4x4 cua diem cuoi trong he de.
Mat4 forward(const std::array<double, 6> &q, double toolLength);
// Ma tran -> X Y Z (mm), Rx Ry Rz (do)
std::array<double, 6> toPose(const Mat4 &T);

}  // namespace Kinematics
