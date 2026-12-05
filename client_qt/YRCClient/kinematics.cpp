#include "kinematics.h"

#include <cmath>

namespace Kinematics {

static constexpr double PI = 3.14159265358979323846;
static double rad(double d) { return d * PI / 180.0; }

Mat4 identity() {
    Mat4 m{};
    for (int i = 0; i < 4; ++i) m[i][i] = 1.0;
    return m;
}

Mat4 mul(const Mat4 &a, const Mat4 &b) {
    Mat4 c{};
    for (int i = 0; i < 4; ++i)
        for (int j = 0; j < 4; ++j)
            for (int k = 0; k < 4; ++k)
                c[i][j] += a[i][k] * b[k][j];
    return c;
}

Mat4 rotX(double deg) {
    double c = std::cos(rad(deg)), s = std::sin(rad(deg));
    Mat4 m = identity();
    m[1][1] = c; m[1][2] = -s;
    m[2][1] = s; m[2][2] = c;
    return m;
}

Mat4 rotY(double deg) {
    double c = std::cos(rad(deg)), s = std::sin(rad(deg));
    Mat4 m = identity();
    m[0][0] = c;  m[0][2] = s;
    m[2][0] = -s; m[2][2] = c;
    return m;
}

Mat4 rotZ(double deg) {
    double c = std::cos(rad(deg)), s = std::sin(rad(deg));
    Mat4 m = identity();
    m[0][0] = c; m[0][1] = -s;
    m[1][0] = s; m[1][1] = c;
    return m;
}

Mat4 trans(double x, double y, double z) {
    Mat4 m = identity();
    m[0][3] = x; m[1][3] = y; m[2][3] = z;
    return m;
}

Mat4 forward(const std::array<double, 6> &q, double toolLength) {
    const double s = q[0], l = q[1], u = q[2], r = q[3], b = q[4], t = q[5];
    Mat4 T = rotZ(s);                                   // truc S quay quanh Z de
    T = mul(T, mul(trans(A1, 0, D1), rotY(l)));         // truc L: L+ tay duoi nga ve phia truoc
    T = mul(T, mul(trans(0, 0, A2), rotY(-u)));         // truc U: U+ tay tren ngang len
    T = mul(T, rotX(r));                                // truc R quay quanh tay tren
    T = mul(T, mul(trans(D4, 0, 0), rotY(b)));          // truc B tai tam co tay: B+ gap xuong
    T = mul(T, mul(rotX(t), trans(D6, 0, 0)));          // truc T, toi mat bich
    T = mul(T, mul(rotY(90), rotZ(180)));               // doi sang he mat bich Yaskawa (Z ra khoi mat bich)
    return mul(T, trans(0, 0, toolLength));             // diem cuoi dung cu
}

std::array<double, 6> toPose(const Mat4 &T) {
    double sy = -T[2][0];
    sy = sy > 1 ? 1 : (sy < -1 ? -1 : sy);
    double ry = std::asin(sy), rx, rz;
    if (std::fabs(std::cos(ry)) > 1e-9) {
        rx = std::atan2(T[2][1], T[2][2]);
        rz = std::atan2(T[1][0], T[0][0]);
    } else {                                            // ky di |Ry| = 90: dat Rx = 0
        rx = 0;
        rz = std::atan2(-T[0][1], T[1][1]);
    }
    return {T[0][3], T[1][3], T[2][3], rx * 180 / PI, ry * 180 / PI, rz * 180 / PI};
}

}  // namespace Kinematics
