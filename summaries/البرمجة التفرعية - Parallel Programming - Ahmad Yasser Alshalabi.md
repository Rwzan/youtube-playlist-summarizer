# البرمجة التفرعية - Parallel Programming
**Channel:** Ahmad Yasser Alshalabi
**Playlist Link:** https://www.youtube.com/playlist?list=PLIR-0prHqB0zyjX24hRp-W7H9cdvGdblN

---

## 1. [lect02](https://www.youtube.com/watch?v=sjG1rJlkuc0)
**Video Link:** https://www.youtube.com/watch?v=sjG1rJlkuc0

This video lecture provides an introduction to the virtual machine environment used in the course, covering its components and software setup. 

* The instructor introduces the concept of virtual machines (VMs) and explains that they are pre-configured software environments used for the course, helping students avoid configuration issues.
* Different VM software options are discussed, with VMware being the primary choice for the course, although alternatives like VirtualBox and Microsoft Hyper-V are also mentioned.
* The video reviews the tools and Integrated Development Environments (IDEs) available within the VM, such as various versions of Visual Studio (2006, 2010, etc.).
* The lecture highlights the importance of using specific path and environment setups to ensure seamless compilation and execution of code within the virtual machine.

---

## 2. [lect03](https://www.youtube.com/watch?v=8AGzS0L8zi8)
**Video Link:** https://www.youtube.com/watch?v=8AGzS0L8zi8

Here's a summary of the 'lect03' video:

This video is about file compilation, process execution, and process management using a command-line interface, likely in a Linux or Unix-like environment. It covers compiling source code into executable files, managing system processes, and handling program tasks and functions.

* Compiling source code (like `hello.c`) into executable files (`hello.exe`) using command-line compilers like `cc`.
* Running executable files and handling program tasks, including executing programs with or without specific flags.
* Managing processes and system tasks, such as process IDs and system tasks.
* Integrating functions and managing process execution, specifically focusing on process and function integration and system tasks.

---

## 3. [lect04 Screen Stream](https://www.youtube.com/watch?v=6TN6KBVbniU)
**Video Link:** https://www.youtube.com/watch?v=6TN6KBVbniU

Here's a summary of the 'lect04 Screen Stream' video:

This lecture covers fundamental concepts in the BVM (Block-based Virtual Machine), focusing on creating, ranking, and obtaining unique identifiers for parent-child tasks and tasks assigned to different departments. Key topics include utilizing the Virtual Machine, setting up Visual Studio environments, and managing library folders and network connections.

* **BVM Fundamentals:** Explores creating and ranking tasks, assigning unique identifiers, and handling inter-departmental task assignments.
* **Development Environment:** Guides setting up the BVM and Visual Studio (versions 6 and 2013) on virtual machines like Windows 7 and Linux.
* **Tool and Library Management:** Discusses using specific library folders (e.g., `BBV_R_UNIT`) and tools for managing network configurations.
* **Scripting and Compilation:** Details the process of compiling scripts, managing workspaces, and using execution blocks (`executables`) for task management.
* **Error Handling and Troubleshooting:** Highlights common pitfalls in task execution and library paths, providing solutions for smooth integration.

---

## 4. [lect05 Screen Stream x264 001](https://www.youtube.com/watch?v=ql7IzuGTlFc)
**Video Link:** https://www.youtube.com/watch?v=ql7IzuGTlFc

Here is a 2-sentence overview followed by key bullet points summarizing the YouTube video transcript:

This fifth and final session on PVM (Parallel Virtual Machine) covers the concepts of strides, process groups, and collective operations such as broadcast, scatter, gather, and reduce. The lecture explains how to manage data distribution and synchronization among parent and child tasks, concluding with a walkthrough of sample C++ code that implements these parallel programming techniques.

* **The Concept of Strides:** A stride (similar to "stride" in parallel computing or "skip" in arrays) defines the spacing when sending data blocks to different child processes, allowing for either contiguous or skipped block transmissions.
* **Groups and Collective Operations:** Processes can be organized into logical groups where tasks act as peers rather than strictly parents and children, enabling collective communication operations like broadcasting.
* **Scatter, Gather, and Reduce Operations:** 
  * **Scatter:** Distributes segments of a large data array from a root task to all tasks in a group based on their ranks.
  * **Gather:** Collects data blocks from all group members back into a single array at the root task.
  * **Reduce:** Performs mathematical operations (such as sum) on distributed data from all tasks and aggregates the result at the root.
* **Synchronization and Task Management:** The lecture highlights synchronization using barriers (`pvm_barrier`) to ensure all tasks join a group before proceeding, as well as functions to retrieve local task IDs within specific groups (`pvm_in_group`).
* **Code Implementation:** The session concludes by reviewing sample PVM programs in C++ that demonstrate parent-child process spawning, multicast communication, collective routines, and proper group cleanup.

---

## 5. [lect06 Screen Stream x264](https://www.youtube.com/watch?v=J7G2GePGnJM)
**Video Link:** https://www.youtube.com/watch?v=J7G2GePGnJM

**Overview:**
This video lecture introduces the MPI (Message Passing Institute) library as a tool for parallel computing, detailing its installation, configuration in Visual Studio, and basic operational functions. It covers fundamental concepts of parallel programming such as blocking and non-blocking communication, synchronous versus asynchronous messaging, and how to write basic send and receive programs.

**Key Points:**
* **MPI Setup and Environment:** Explains how to install MPI (MPI-CH2), set up environment paths, and configure project property sheets in Visual Studio (2005 to 2010 and later) to seamlessly include MPI headers and libraries across different projects.
* **Basic MPI Operations:** Demonstrates the core lifecycle of an MPI program, which requires initialization (`MPI_Init`), determining the total number of tasks (`MPI_Comm_size`), identifying the current task's rank (`MPI_Comm_rank`), and termination (`MPI_Finalize`).
* **Communication Types (Blocking vs. Non-Blocking):** Differentiates between blocking communication (where execution pauses until data is safely copied or acknowledged) and non-blocking communication (which initiates a request without waiting immediately, allowing tasks to run concurrently).
* **Ordering and Fairness:** Highlights that MPI guarantees message ordering (messages sent in a specific order are received in that same order), but does not guarantee fairness regarding which arriving message is processed first when multiple tasks communicate simultaneously.
* **Practical Examples:** Reviews code examples like calculating Pi using random numbers and implementing ring-based send/receive communications between multiple tasks using external executors (`mpiexec`).

---

## 6. [lect07 Screen Stream x264](https://www.youtube.com/watch?v=ASXD-qn86mA)
**Video Link:** https://www.youtube.com/watch?v=ASXD-qn86mA

Here is a summary of the YouTube video transcript 'lect07 Screen Stream x264':

**Overview:**
This lecture discusses parallel programming concepts using MPI and PVM, focusing on matrix-vector multiplication algorithms and how to handle cases where matrix rows do not divide evenly among tasks. It also covers collective communication routines (such as broadcast, scatter, gather, and reduction) and how to define custom derived data types in MPI.

* **Matrix-Vector Multiplication & Task Distribution:** The basic operation multiplies a matrix by a vector, which requires tasks to share vector data using broadcast or communication steps. If the number of matrix rows does not divide evenly by the task count, extra zero-padded rows are added to balance the workload.
* **Vertical and Block Distribution:** For more complex tasks, data can be distributed vertically or in blocks, requiring either element-by-element redistribution or specialized communication so that each task can compute its corresponding output elements.
* **Collective Communication Routines:** MPI provides utility functions like `MPI_Bcast`, `MPI_Scatter`, `MPI_Gather`, and `MPI_Reduce` to simplify data distribution and collection across all tasks in a communicator without needing manual loops.
* **Reduction and Other Advanced Routines:** The lecture highlights reduction operations (including logical, bitwise, and vector reductions like `MPI_Reduce_scatter`), synchronization via `MPI_Barrier`, and all-to-all exchanges.
* **Derived Data Types in MPI:** To make communication of non-contiguous data more efficient, MPI allows the creation of custom data types such as contiguous blocks, vectors, indexed arrays, and structures (`MPI_Type_struct`).

---

## 7. [lect08 Screen Stream x264](https://www.youtube.com/watch?v=5pj0OqmI0iw)
**Video Link:** https://www.youtube.com/watch?v=5pj0OqmI0iw

Here is a 2-sentence overview and key bullet points summarizing the video transcript:

**Overview:** 
This final lecture concludes the course by covering advanced parallel computing concepts using the MPI ecosystem, including communicators, groups, and Cartesian topologies. The instructor also outlines important upcoming dates for project submissions, interviews, and quizzes.

**Key Bullet Points:**
* **Apache and Ecosystems:** The concept of an "ecosystem" (such as Hadoop or Apache) is explained as an integrated system for data processing, noting that open-source tools from Apache are widely used globally.
* **Course and Project Deadlines:** Final project reports are due on the 23rd at 1:00 PM, followed by a quiz and subsequent project defense interviews (lasting 5–10 minutes) on scheduled dates.
* **Grading Policy:** The project is worth 20 points (including the interview) and the quiz is worth 10 points; grading policies are strict, final, and non-negotiable.
* **MPI Groups and Communicators:** The lecture details how to divide tasks by creating groups (`MPI_Group`) and wrapping them into custom intra-communicators (`MPI_Comm_create`) to perform collective operations on subsets of processes.
* **Cartesian Topologies:** The instructor explains how to map tasks into multi-dimensional grid spaces using `MPI_Cart_create`, allowing processes to easily determine their coordinates and communicate with neighboring nodes (up, down, left, right).

---

