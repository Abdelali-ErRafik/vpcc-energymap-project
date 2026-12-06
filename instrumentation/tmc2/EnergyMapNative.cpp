#include "EnergyMapNative.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdlib>
#include <ctime>
#include <fcntl.h>
#include <glob.h>
#include <iomanip>
#include <iostream>
#include <mutex>
#include <sstream>
#include <string>
#include <thread>
#include <unistd.h>
#include <vector>

namespace energy_map {
namespace {
using Clock = std::chrono::steady_clock;
double millis(Clock::duration d) { return std::chrono::duration<double, std::milli>(d).count(); }
double cpu() { return 1000.0 * std::clock() / CLOCKS_PER_SEC; }
double setting(const char* key, double fallback) {
  const char* value = std::getenv(key);
  if (!value) return fallback;
  char* end = nullptr;
  double number = std::strtod(value, &end);
  return end != value && *end == 0 && std::isfinite(number) && number > 0 ? number : fallback;
}
bool enabled() {
  const char* value = std::getenv("ENERGYMAP_NATIVE");
  return value && std::string(value) == "1";
}
struct Counter {
  int fd;
  double maximum, last, total;
  Clock::time_point time;
};
struct Reader {
  std::vector<Counter> counters;
  bool valid = true;
  bool number(int fd, double& out) {
    char buffer[80];
    const auto n = pread(fd, buffer, sizeof(buffer)-1, 0);
    if (n <= 0) return false;
    buffer[n] = 0;
    char* end = nullptr;
    out = std::strtod(buffer, &end);
    return end != buffer && std::isfinite(out) && out >= 0;
  }
  Reader() {
    const char* env = std::getenv("ENERGYMAP_RAPL_ROOT");
    const std::string root = env ? env : "/sys/class/powercap";
    glob_t paths{};
    glob((root + "/intel-rapl:*").c_str(), 0, nullptr, &paths);
    for (size_t i = 0; i < paths.gl_pathc; ++i) {
      std::string path = paths.gl_pathv[i];
      std::string leaf = path.substr(path.find_last_of('/') + 1);
      if (std::count(leaf.begin(), leaf.end(), ':') != 1) continue;
      int range = open((path + "/max_energy_range_uj").c_str(), O_RDONLY | O_CLOEXEC);
      int fd = open((path + "/energy_uj").c_str(), O_RDONLY | O_CLOEXEC);
      double maximum = 0, raw = 0;
      bool ok = range >= 0 && fd >= 0 && number(range, maximum) && maximum > 0 && number(fd, raw) && raw < maximum;
      if (range >= 0) close(range);
      if (!ok) { if (fd >= 0) close(fd); valid = false; continue; }
      counters.push_back({fd, maximum, raw, 0, Clock::now()});
    }
    globfree(&paths);
    if (counters.empty()) valid = false;
  }
  ~Reader() { for (const auto& c : counters) close(c.fd); }
  double read() {
    if (!valid) return NAN;
    double sum = 0;
    for (auto& c : counters) {
      double raw;
      auto now = Clock::now();
      // A long unsampled gap could hide multiple wraps: invalidate it.
      if (!number(c.fd, raw) || raw >= c.maximum ||
          millis(now-c.time) * setting("ENERGYMAP_POWER_BOUND_W", 120) * 1000 >= c.maximum) {
        valid = false; return NAN;
      }
      double delta = raw-c.last;
      if (delta < 0) delta += c.maximum;
      c.total += delta / 1000000.0;
      c.last = raw; c.time = now; sum += c.total;
    }
    return sum;
  }
};
Reader& reader() { static Reader value; return value; }
const char* patchNames[] = {"spatial_preparation", "normal_estimation", "segmentation_refinement", "connected_components", "patch_construction_finalization"};
const char* videoNames[] = {"preparation_finalization", "prediction_mode_decisions", "transform_quantization_reconstruction", "final_entropy_coding", "reconstruction_filtering"};
struct Bucket {
  double wall = 0, cpu = 0, energy = 0, allocatedWall = 0;
  unsigned long calls = 0, shortIntervals = 0;
};
struct Frame {
  std::string name;
  int kind = -1, active = 0;
  Clock::time_point start, lastWall;
  double cpuStart = 0, lastCpu = 0, before = NAN, lastEnergy = NAN;
  double floor = setting("ENERGYMAP_MIN_STAGE_MS", 10);
  double period = setting("ENERGYMAP_SAMPLE_MS", 5);
  std::array<Bucket,5> buckets;
  std::mutex mutex;
  std::condition_variable wake;
  bool stop = false;
  std::thread worker;
  Frame* previous = nullptr;
  Frame(const char* n) : name(n) {
    if (name == "patch_generation") { kind = PATCH; active = 4; }
    if (name == "geometry_video_encoding_d0" || name == "geometry_video_encoding_d1" ||
        name == "attribute_video_encoding_t0" || name == "attribute_video_encoding_t1") kind = VIDEO;
    before = lastEnergy = reader().read();
    start = lastWall = Clock::now(); cpuStart = lastCpu = cpu();
    if (kind >= 0) buckets[active].calls++;
    if (kind == VIDEO) {
      worker = std::thread([this] {
        std::unique_lock<std::mutex> guard(mutex);
        while (!wake.wait_for(guard, std::chrono::duration<double,std::milli>(period), [this]{return stop;})) {
          flush(); allocate(reader().read());
        }
      });
    }
  }
  void flush() {
    auto now = Clock::now();
    // HM may switch categories millions of times: do NOT issue a CPU-clock
    // system call on every switch. Its CPU shares, like energy shares, are
    // sampled estimates; parent process CPU time is still measured directly.
    double c = kind == VIDEO ? lastCpu : cpu();
    if (kind >= 0) {
      buckets[active].wall += millis(now-lastWall);
      if (kind != VIDEO) buckets[active].cpu += c-lastCpu;
    }
    lastWall = now; lastCpu = c;
  }
  void allocate(double energy) {
    double c = cpu();
    double total = 0;
    for (const auto& b : buckets) total += b.wall-b.allocatedWall;
    for (auto& b : buckets) {
      if (total > 0) b.cpu += (c-lastCpu) * (b.wall-b.allocatedWall)/total;
      if (total > 0 && std::isfinite(energy) && std::isfinite(lastEnergy))
        b.energy += (energy-lastEnergy) * (b.wall-b.allocatedWall)/total;
      b.allocatedWall = b.wall;
    }
    lastEnergy = energy;
    lastCpu = c;
  }
  int change(int next) {
    std::lock_guard<std::mutex> guard(mutex);
    auto boundary = lastWall;
    flush();
    if (kind == PATCH) {
      double after = reader().read();
      if (std::isfinite(after) && std::isfinite(lastEnergy)) buckets[active].energy += after-lastEnergy;
      if (millis(lastWall-boundary) < floor) buckets[active].shortIntervals++;
      lastEnergy = after;
    }
    int prev = active; active = next; buckets[active].calls++;
    return prev;
  }
  void emit(const std::string& stage, const std::string& parent, double wall, double usedCpu,
            double raw, const char* method, const std::string& status,
            unsigned long calls, unsigned long shortIntervals) {
    const bool usable = status == "ok" || status == "estimated";
    std::ostringstream out;
    out << std::setprecision(12) << "ENERGYMAP_NATIVE|" << stage << '|' << parent << '|'
        << wall << '|' << usedCpu << '|';
    if (std::isfinite(raw)) out << raw;
    out << '|'; if (usable) out << raw;
    out << '|' << method << '|' << status << '|' << calls << '|' << shortIntervals << '\n';
    std::cout << out.str();
  }
  void finish() {
    if (worker.joinable()) {
      { std::lock_guard<std::mutex> guard(mutex); stop = true; }
      wake.notify_one(); worker.join();
    }
    auto boundary = lastWall;
    flush(); double after = reader().read();
    if (kind == VIDEO) allocate(after);
    if (kind == PATCH) {
      if (std::isfinite(after) && std::isfinite(lastEnergy)) buckets[active].energy += after-lastEnergy;
      if (millis(lastWall-boundary) < floor) buckets[active].shortIntervals++;
    }
    double energy = after-before;
    double wall = millis(lastWall-start);
    std::string status = !std::isfinite(energy) ? "rapl_unavailable" :
      wall < floor ? "short_interval_unreliable" : energy <= 0 ? "zero_delta_unreliable" :
      energy/(wall/1000) > setting("ENERGYMAP_POWER_BOUND_W",120)*reader().counters.size() ? "implausible_power" : "ok";
    emit(name, "", wall, lastCpu-cpuStart, energy, "direct_rapl", status, 1, 0);
    if (kind >= 0) for (size_t i = 0; i < buckets.size(); ++i) {
      const auto& b = buckets[i];
      std::string childStatus = status;
      if (b.calls == 0) childStatus = "not_executed";
      else if (status == "ok") childStatus = kind == VIDEO ? "estimated" :
        b.shortIntervals ? "short_intervals_unreliable" : b.energy <= 0 ? "zero_delta_unreliable" : "ok";
      emit(name + "." + (kind == PATCH ? patchNames[i] : videoNames[i]), name,
           b.wall, b.cpu, std::isfinite(energy) ? b.energy : NAN,
           kind == VIDEO ? "sampled_time_attribution" : "direct_rapl", childStatus, b.calls, b.shortIntervals);
    }
  }
};
thread_local Frame* current = nullptr;
}
Parent::Parent(const char* name) {
  if (!enabled()) return;
  auto* f = new Frame(name); f->previous = current; current = f; frame_ = f;
}
Parent::~Parent() { finish(); }
void Parent::finish() {
  if (!frame_) return;
  auto* f = static_cast<Frame*>(frame_); f->finish(); current = f->previous; delete f; frame_ = nullptr;
}
Category::Category(int category, Kind kind) {
  if (current && current->kind == kind && category >= 0 && category < 5) {
    if (current->active == category) return;
    frame_ = current; previous_ = current->change(category);
  }
}
Category::~Category() { finish(); }
void Category::finish() {
  if (frame_) { static_cast<Frame*>(frame_)->change(previous_); frame_ = nullptr; }
}
}
