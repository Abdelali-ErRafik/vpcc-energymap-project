#pragma once

// One shared profiler instance is linked into TMC2 and HM. Profiling is opt-in
// through ENERGYMAP_NATIVE=1; normal encoder output/behaviour is preserved.
namespace energy_map {
enum Kind { PATCH, VIDEO };
class Parent {
 public:
  explicit Parent(const char* name);
  ~Parent();
  void finish();
 private:
  void* frame_ = nullptr;
  Parent(const Parent&) = delete;
  Parent& operator=(const Parent&) = delete;
};
class Category {
 public:
  Category(int category, Kind kind);
  ~Category();
  void finish();
 private:
  void* frame_ = nullptr;
  int previous_ = 0;
  Category(const Category&) = delete;
  Category& operator=(const Category&) = delete;
};
}
