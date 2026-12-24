# Parallel Programming - CS Level 2 Semester 4
**Channel:** Hazem Ahmed
**Playlist Link:** https://www.youtube.com/playlist?list=PLV5pPixZOW_4

---

## 1. [Parallel Programming - Section 1](https://www.youtube.com/watch?v=p2uLB3N8-vI)
**Video Link:** https://www.youtube.com/watch?v=p2uLB3N8-vI

This YouTube video is the first section of a Parallel Programming tutorial, explaining the fundamental concepts of parallel computing compared to traditional sequential programming. The speaker demonstrates the use of OpenMP library functions in C/C++ to manage threads and processes for concurrent task execution.

* **Sequential vs. Parallel Programming:** Traditional programming (sequential) executes code line-by-line using a single thread, whereas parallel programming utilizes multiple threads to execute tasks simultaneously.
* **CPU Cores and Hyper-Threading:** Modern CPUs use multiple physical cores, which often feature hyper-threading (e.g., 6 physical cores providing 12 logical threads) to handle complex processes and multiple smaller tasks concurrently.
* **OpenMP Library (`omp.h`):** The tutorial introduces the OpenMP library and the `#pragma omp parallel` directive, which instructs the compiler to execute code sections in parallel across all available threads.
* **Thread Identification and Management Functions:** Key functions like `omp_get_thread_num()`, `omp_get_num_procs()`, and `omp_get_max_threads()` are demonstrated to retrieve current thread IDs, active thread counts, and maximum processor capacities.
* **Formatting and Output Rules:** The video explains the strict requirement of using proper format specifiers (such as `%d` for integers and `%f` for floats) inside `printf` statements in C, noting that unlike C++, type mismatches in parallel programming can lead to garbage output.

---

## 2. [Parallel Programming - Section 2](https://www.youtube.com/watch?v=6C4WJqrye-s)
**Video Link:** https://www.youtube.com/watch?v=6C4WJqrye-s

Here is a summary of the YouTube video transcript for 'Parallel Programming - Section 2':

This tutorial video covers practical parallel programming concepts in C++ using OpenMP, specifically explaining how to control thread allocation and manage variable scopes within parallel regions. The instructor demonstrates how to restrict the number of threads executed and how the choice between shared and private variables affects data modification across multiple threads.

* **Thread Count Control (`omp_set_num_threads` / `num_threads`):** This function or clause allows developers to explicitly define the exact number of threads the compiler is allowed to use for executing a parallel task, rather than relying on the default hardware limit.
* **Conditional Parallel Execution (`if` clause):** Similar to standard programming logic, an `if` condition can be added to parallel pragmas; if the condition evaluates to true, the parallel code executes across threads, otherwise, it is bypassed or executed sequentially.
* **Shared Variables:** Variables defined outside a parallel region default to being shared, meaning all threads have simultaneous access and can directly modify their values, passing accumulated changes sequentially from one thread to the next.
* **Private Variables (`private` clause):** Marking a variable as private isolates it within each thread's local scope, preventing threads from sharing or modifying a single common value and causing each thread to maintain its own independent instance of that variable.

---

## 3. [Parallel Programming - Section 3](https://www.youtube.com/watch?v=d2NU0DqpRII)
**Video Link:** https://www.youtube.com/watch?v=d2NU0DqpRII

Here is a summary of the 'Parallel Programming - Section 3' video transcript:

**Overview:**
This video tutorial explains how to use `for` loops in parallel programming using OpenMP, focusing on workload distribution and data reduction. It demonstrates how the `pragma omp for` directive splits loop iterations across multiple threads to prevent output clutter, and introduces the `reduction` clause for efficiently aggregating results.

**Key Bullet Points:**
* **The `for` Loop Challenge:** In parallel programming, running a standard `for` loop without control causes every thread to execute the entire loop independently, leading to massive and redundant outputs.
* **Work Distribution (`pragma omp for`):** Adding `#pragma omp for` divides the loop's iterations evenly among the available threads, ensuring each thread only processes and outputs its assigned portion.
* **Ordering Outputs (`ordered`):** The `#pragma omp ordered` directive can be used in conjunction with the loop pragma to ensure specific sections of the output are printed in the correct, sequential order.
* **The Reduction Function (`reduction`):** The `reduction` clause (e.g., for addition) simplifies accumulating values across multiple threads by having each thread compute a partial result, which is then automatically combined into a single final output (such as the sum of numbers from 1 to 100).
* **Flexible Operations:** Reduction is not limited to addition; it can also be applied to other mathematical operations like multiplication, subtraction, or division to perform efficient summary calculations within parallel loops.

---

## 4. [Parallel Programming - Section 4 & 5](https://www.youtube.com/watch?v=Ws1RM0wca_k)
**Video Link:** https://www.youtube.com/watch?v=Ws1RM0wca_k

Here is a summary of the 'Parallel Programming - Section 4 & 5' video transcript:

**Overview:**
This video tutorial covers advanced parallel programming concepts in C++ using OpenMP, focusing on control flow, synchronization, performance measurement, and execution modifiers. The instructor explains how to manage thread execution using constructs like Single, Master, Barriers, Critical sections, and Nowait clauses to prevent race conditions and optimize performance.

**Key Bullet Points:**
* **Single and Master Constructs:** The `single` directive ensures a block of code is executed by only one arbitrary thread, while the `master` directive ensures execution is restricted strictly to the primary thread (thread ID 0).
* **Barrier Synchronization:** The `barrier` directive acts as a checkpoint, forcing all threads to complete the preceding tasks before any thread is allowed to proceed to the subsequent code block.
* **Critical Sections and Race Conditions:** The `critical` directive prevents race conditions by allowing only one thread at a time to modify shared variables, ensuring data integrity at the cost of increased execution time.
* **Performance Measurement (`omp_get_time`):** The OpenMP time function is used to measure and compare execution durations, demonstrating that using synchronization mechanisms like critical sections significantly increases runtime.
* **Nowait Clause:** The `nowait` clause removes the implicit barrier at the end of loops or single constructs, allowing threads to proceed immediately to the next task without waiting for other threads to finish.

---

## 5. [Parallel Programming - Section 6](https://www.youtube.com/watch?v=EDio-yePJKI)
**Video Link:** https://www.youtube.com/watch?v=EDio-yePJKI

This YouTube video transcript from a parallel programming lecture explains the concepts of the `firstprivate` and `lastprivate` clauses in OpenMP. It demonstrates how these clauses help manage variables and prevent race conditions without needing to explicitly order thread execution.

* **Overview of `firstprivate`:** This clause prevents race conditions while ensuring that each thread initializes its copy of a shared variable using its original, starting value rather than a random or zero value.
* **Preserving Original Values:** Even if multiple threads modify a shared variable within a parallel scope, `firstprivate` ensures they all begin their operations based on the initial pre-loop value.
* **Overview of `lastprivate`:** This clause assigns the final logical value produced by the last iteration of a parallel loop back to the sequential variable outside the loop, ignoring the disordered execution of intermediate threads.
* **Practical Analogy for `lastprivate`:** It acts like a supervisor who ignores the chaotic, out-of-order completion times of individual worker threads and retrieves only the correct result generated by the final task.

---

## 6. [Parallel Programming - Section 7](https://www.youtube.com/watch?v=pZubiVoA02o)
**Video Link:** https://www.youtube.com/watch?v=pZubiVoA02o

This concluding lecture on parallel programming focuses on loop scheduling in OpenMP, specifically explaining how iterations are distributed among threads using static and dynamic methods. The instructor demonstrates practical C++ code examples to illustrate how threads process workloads under different scheduling configurations.

* **Loop Scheduling with OpenMP:** The tutorial demonstrates how to use the `#pragma omp for schedule` directive to manage how loop iterations are assigned to multiple threads.
* **Static Scheduling:** In static scheduling, workloads are divided and assigned to threads evenly and permanently before execution begins, regardless of individual thread performance.
* **Dynamic Scheduling:** Dynamic scheduling distributes tasks flexibly during runtime, assigning smaller chunks of work to threads based on their availability and processing speed.
* **Workload Distribution Example:** Using examples with a specific number of iterations and chunk sizes, the video highlights how static splits remain fixed while dynamic allocations vary between runs.

---

## 7. [Parallel Programming - Exercising Tasks](https://www.youtube.com/watch?v=P9uF3W5ueOg)
**Video Link:** https://www.youtube.com/watch?v=P9uF3W5ueOg

Here is a summary of the YouTube video transcript titled 'Parallel Programming - Exercising Tasks':

**Overview**
This video walks through four programming tasks designed to help students prepare for an upcoming parallel programming quiz. The tutorial covers creating a parallel region, modifying loop behaviors, utilizing conditional parallel execution, and calculating the dot product of two arrays safely.

**Key Bullet Points:**
* **Task 1: Basic Parallel Region & Thread Identification:** Demonstrates how to create a parallel region with a specified number of threads, retrieve the current thread's ID, get the total number of active threads, and query the system's logical processor count.
* **Task 2: Loop Execution & ASCII Mapping:** Explains how to create two separate loops within a parallel region—one printing numbers from 1 to 10 and another printing lowercase letters (a to j) using their corresponding ASCII decimal values. It also demonstrates how to remove the default implicit barrier using the `nowait` clause so threads can proceed immediately upon finishing their work.
* **Task 3: Conditional Parallel Execution:** Shows how to use an `if` condition in a parallel region to conditionally execute code in parallel only if a certain runtime condition is met (e.g., checking if the maximum thread count matches the logical processors), otherwise falling back to serial execution.
* **Task 4: Dot Product Calculation:** Explains how to calculate the dot product of two similarly sized arrays across multiple threads using a shared loop while preventing race conditions.

---

