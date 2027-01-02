// hands_fun.h - the two hands of the robot, shared by the lambdas in hands.yaml.
#pragma once
#include "Hand.h"

inline Hand &leftHand() { static Hand h; return h; }
inline Hand &rightHand() {
  static Hand h;
  static bool first = true;
  if (first) { h.thumbRight = false; first = false; }   // both thumbs point at the face
  return h;
}
