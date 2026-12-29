#pragma once
#include <map>
#include <string>
class Preferences {
 public:
  bool begin(const char *, bool = false) { return true; }
  int getInt(const char *k, int d = 0) { auto i = m_.find(k); return i == m_.end() ? d : i->second; }
  size_t putInt(const char *k, int v) { m_[k] = v; return 4; }
 private:
  std::map<std::string, int> m_;
};
