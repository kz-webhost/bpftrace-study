#include <unistd.h>

__attribute__((noinline)) void work(void) {
  usleep(10000);
}

int main(void) {
  while (1) work();
}
