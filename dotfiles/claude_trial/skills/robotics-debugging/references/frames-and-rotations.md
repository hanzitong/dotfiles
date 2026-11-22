# 座標系と回転

## REP-103 の約束

| 対象 | REP-103 の約束 |
|---|---|
| 単位 | SI 単位(長さ m、質量 kg、時間 s、力 N)を使う。角度は rad で表す。 |
| 機体の座標系(`base_link` など) | 右手系で、x 軸が前、y 軸が左、z 軸が上を向く。 |
| 地上に固定した座標系 | ENU で、x 軸が東、y 軸が北、z 軸が上を向く。 |
| 光学座標系(名前が `_optical` で終わるフレーム) | z 軸が前、x 軸が右、y 軸が下を向く。 |
| roll・pitch・yaw | 固定した x 軸・y 軸・z 軸のまわりの回転である。`tf2::Quaternion::setRPY(roll, pitch, yaw)` の回転行列は R = Rz(yaw)·Ry(pitch)·Rx(roll) である。 |

光学座標系と機体の座標系は、軸の向きが違う。そのため、カメラで測った位置を機体の座標系で使う処理で、符号の誤りが最も起きやすい。Claude は、カメラのフレームと光学フレームの間の回転を TF に置き、軸を手で入れ替えない。

## REP-105 のフレーム

- フレームの木は `map` → `odom` → `base_link` の形をとる。矢印は親フレームから子フレームへの向きを表す。
- `odom` フレームは連続に動くが、時間とともにずれる。`map` フレームはずれないが、不連続に跳びうる。
- 1つのフレームの親は1つだけである。2つのノードが同じ子フレームを配信すると、TF の値がちらつく。

## クォータニオンの並び

ライブラリごとに、クォータニオンの成分の並びが違う。並びを取り違えると、回転が別の回転になるだけで、エラーは出ない。

| 型・関数 | 成分の並び |
|---|---|
| `geometry_msgs::msg::Quaternion` | フィールドは x, y, z, w |
| `tf2::Quaternion(x, y, z, w)` | 引数は x, y, z, w |
| `Eigen::Quaterniond(w, x, y, z)` | 引数は **w が先頭** |
| `Eigen::Quaterniond::coeffs()`、4要素のベクトルからの構築 | x, y, z, w |
| `tf_transformations`(ROS 2 の Python) | x, y, z, w |
| `scipy.spatial.transform.Rotation.from_quat` | 既定は x, y, z, w |
| `transforms3d` | w, x, y, z |

メッセージと Eigen の型を相互に変換するとき、Claude は、`tf2_eigen` が提供する `tf2::fromMsg` と `tf2::toMsg` を使い、成分を手で並べ替えない。

## オイラー角

- 姿勢のクォータニオン (x, y, z, w) からヨー角を取り出す式は、yaw = atan2(2(w·z + x·y), 1 − 2(y² + z²)) である。
- Eigen の `eulerAngles(2, 1, 0)` は、最初の角(ヨー角)を [0, π] の範囲に収める。そのため、ヨー角が負の姿勢に対して、`eulerAngles` はヨー角を π ずらした別の組を返す。Claude は、ヨー角を取り出す目的に `eulerAngles` を使わない。
- Claude は、オイラー角どうしを足したり平均したりしない。回転の合成には、クォータニオンか回転行列を使う。

## 角度の折り返し

- Claude は、角度の差を [−π, π] の範囲に折り返してから使う。C++ では `std::remainder(a - b, 2.0 * M_PI)`、Python では `math.remainder(a - b, 2 * math.pi)` で折り返す。
- ±π の境目をまたぐ目標に PID をかけると、折り返していない誤差は 2π に近い値になり、制御器は目標と逆の向きに回る。
