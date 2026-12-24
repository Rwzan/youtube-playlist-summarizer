# نظم موزعة
**Channel:** Ali Esmaeel
**Playlist Link:** https://www.youtube.com/playlist?list=PLwKVf1BjLgzUL109Y9wkZyluxo6Q9Mz08

---

## 1. [نظم موزعة - المحاضرة الثالثة - الاستدعاء عن بعد](https://www.youtube.com/watch?v=GPE7CfQsi5E)
**Video Link:** https://www.youtube.com/watch?v=GPE7CfQsi5E

This lecture discusses process communication in distributed systems, focusing on request-reply protocols, remote procedure calls (RPC), and remote method invocation (RMI). It explains the underlying architecture of middleware layers and how various communication methods are implemented.

*   **Communication Protocols:** The lecture covers request-reply protocols (like send and receive), emphasizing their role in facilitating communication between client and server processes in distributed systems.
*   **Remote Procedure Calls (RPC):** RPC allows a program to execute a procedure located on another computer in a network, abstracting the network details to make it look like a local call.
*   **Remote Method Invocation (RMI):** RMI extends RPC to object-oriented programming, enabling an object on one Java Virtual Machine to invoke methods on an object in another JVM.
*   **Middleware Layers:** The communication mechanism relies on a middleware layer divided into lower-level connection protocols and upper-level invocation protocols to manage process interactions.
*   **Reliability and Handling Failures:** The video highlights protocol enhancements for handling message delivery guarantees, retransmissions, and duplicate request filtering to ensure robust distributed communication.

---

## 2. [النظم الموزعة - المحاضرة الثالثة - استدعاء الطريقة عن بعد](https://www.youtube.com/watch?v=XVHn7RZ30yE)
**Video Link:** https://www.youtube.com/watch?v=XVHn7RZ30yE

This lecture on Distributed Systems (Lecture 3: Remote Method Invocation) introduces RMI as Java's object-oriented mechanism for enabling objects on one machine to invoke methods on remote machines. The session covers foundational RMI concepts, distributed object models, interface definitions, and the step-by-step process of developing and executing an RMI-based application.

*   **Distributed Object Models:** Explains how objects interact across networks, differentiating between local and remote methods and establishing the necessity of remote references.
*   **RMI Architecture:** Details the core components of RMI, including the RMI registry, remote interfaces, stub/proxy objects, and skeleton handlers that facilitate client-server communication.
*   **Remote Method Invocation Workflow:** Outlines the sequence of events during a remote call, from client stub parameter marshalling and network transmission to server skeleton unmarshalling and method execution.
*   **Application Development Steps:** Guides through creating RMI applications, covering registry setup, interface implementation, server binding, and client lookup configuration.

---

## 3. [الأنظمة الموزعة - المحاضرة الرابعة (الجزء الأول)  - الاتصالات غير المباشرة - أنظمة اتصالات المجموعة](https://www.youtube.com/watch?v=n16oPehuUZU)
**Video Link:** https://www.youtube.com/watch?v=n16oPehuUZU

The video lecture explores the concept of indirect communication in distributed systems, specifically focusing on group communication systems. It discusses the differences between direct and indirect communication, contrasting methods like point-to-point and group messaging, and examines various ordering and reliability guarantees within group communication frameworks.

*   **Direct vs. Indirect Communication:** Direct communication requires sender and receiver to be present and aware of each other simultaneously, whereas indirect communication decouples them in time and/or space, often utilizing intermediary storage.
*   **Group Communication Systems:** These systems enable messaging to multiple recipients belonging to a defined group, ensuring messages are delivered to all current members while dealing with dynamic group membership (joins and leaves).
*   **Message Ordering Guarantees:** The lecture covers various ordering models—such as FIFO, Causal, and Total ordering—which dictate the sequence in which messages are delivered and processed by recipients in a distributed environment.
*   **Reliability and Integrity:** Group communication frameworks aim to provide reliability features such as message delivery guarantees, integrity, and fault tolerance, though trade-offs exist between scalability and strict ordering consistency.

---

## 4. [الأنظمة الموزعة - المحاضرة الرابعة الجزء الثاني - أنظمة اتصالات المجموعة](https://www.youtube.com/watch?v=b9z5Sa95c9I)
**Video Link:** https://www.youtube.com/watch?v=b9z5Sa95c9I

This video lecture covers the concepts and architecture of group communication systems, specifically focusing on the JavaGroups framework. It explains how group membership, message transmission, and cluster management work within distributed systems.

* **JavaGroups Framework:** Utilizes group communication protocols implemented in Java to manage clusters, memberships, and message passing.
* **Channels and Sockets:** Employs channels (similar to sockets) to connect members to a cluster and handle reliable message dissemination.
* **Cluster Management:** Handles dynamic member joins and leaves, updating cluster views automatically when the group composition changes.
* **Fragmentation and Merging:** Manages large message fragmentations and handles cluster merging/joining operations reliably.
* **Protocol Stacks:** Relies on layered protocol stacks (such as `GMS` and `UDP`) to ensure ordered message delivery, failure detection, and membership updates.

---

## 5. [خدمات الويب - الجزء الأول](https://www.youtube.com/watch?v=ZPuYO2Et0L4)
**Video Link:** https://www.youtube.com/watch?v=ZPuYO2Et0L4

Certainly! Here's a 2-sentence overview and 3-5 key bullet points summarizing the video:

**Overview:** 
This video introduces the foundational concepts of web services, highlighting their role in enabling communication between diverse applications across networks. It discusses the underlying architecture, protocols, and data formats, such as XML and WSDL, that facilitate seamless interaction and service description in distributed systems.

**Key Bullet Points:**
* **Web Services vs. Web Servers:** A web server provides HTTP services for accessing web pages and resources via URLs, whereas a web service offers programmatic functionality and operations defined by specific interfaces.
* **Interoperability and Protocols:** Web services enable different applications (e.g., written in Java or C++) to communicate over the web, overcoming integration challenges using standardized protocols like HTTP and XML-based data formats.
* **Service Description and Discovery:** Services are defined using descriptions and directory services, allowing clients to discover and interact with them by sending request and response messages.
* **Role of WSDL:** Web Services Description Language (WSDL) is used to describe the web service's interface, operations, and endpoints, enabling clients to understand how to invoke its functionalities.

---

## 6. [التكرار في النظم الموزعة (Replication)](https://www.youtube.com/watch?v=Vfo69TIQPrk)
**Video Link:** https://www.youtube.com/watch?v=Vfo69TIQPrk

This video discusses data replication in distributed systems, explaining how it ensures high availability and consistency across multiple servers. It covers strategies for data consistency, different types of replication methods, and techniques for managing distributed web resources.

*   **Definition & Purpose:** Replication involves creating and storing multiple copies of data across different network nodes to achieve high availability and fault tolerance.
*   **Consistency Challenge:** Maintaining data consistency (data consistency) across all distributed replicas is a primary design goal, achieved through consistency models like linearizability and sequential consistency.
*   **Replication Methods:** Systems use various approaches, such as active and passive replication, web proxies, and distributed name services (DNS) to manage and synchronize data.
*   **Performance vs. Availability:** While replication improves reliability and read performance, it introduces synchronization overhead and consistency challenges during write operations.

---

