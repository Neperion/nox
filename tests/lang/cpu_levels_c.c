/* For cpu_levels_c.nox: wide vectors as C passes them, compiled for every
   processor. */
typedef float v8 __attribute__((vector_size(32), aligned(16)));
typedef int v16 __attribute__((vector_size(64), aligned(16)));

v8 c_scaled(v8 a, float k) { return a * k; }
int c_last(int n, v16 a) { return a[15] + n; }

v8 raised_in_nox(v8 a, int n);
float c_through(v8 a) { return raised_in_nox(a, 3)[7]; }
float c_calls(v8 (*f)(v8 a, float k), v8 a) { return f(a, 2)[1]; }
