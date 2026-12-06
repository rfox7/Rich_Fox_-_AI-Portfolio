# 🤖 Robot Operating System & Platform (ITAI-2374)

**Course:** ITAI-2374 — Robot Operating System & Platform
**Term:** SS 2026, Section 7 | 09/14/2026 – 12/13/2026
**Credits:** 3 (2 lecture, 4 lab)
**Modality:** Hybrid (In-Person)
**Meeting:** Mondays, 6:00 PM – 9:50 PM | Location: C145

**Instructor:** Sitaram Ayyagari
**Email:** sitaram.ayyagari@hccs.edu (use Canvas Inbox preferred)
**Response Time:** ~48 hours for email and grading

**Institution:** Houston City College – Applied AI & Robotics Program
**Status:** ✅ **COMPLETE**

---

## 📚 Welcome to Robotics!

This course explores the principles, methods, and applications of robotics systems and their integration into artificial intelligence and autonomous technologies. You'll investigate how robots perceive, plan, and interact with their environment through sensors, actuators, and control systems.

The course emphasizes both **foundational concepts** and **practical, hands-on skills** using contemporary tools and real-world robotic platforms — while highlighting ethical considerations and the evolving role of robotics in AI-driven systems.

---

## 📖 Course Structure — 16 Modules

### **Module 1: Introduction to Robotics and Autonomous Systems**
*Addresses SLOs: 1, 2*
- Course overview and expectations
- Key applications and industry use cases
- History and evolution of robotics and autonomous systems
- Introduction to the robotics pipeline
- Overview of robotic modalities (manipulation, navigation, interaction)
- Overview of robotics tools and libraries (ROS, Gazebo)
- **Lab:** Environment setup, simple robot simulation and basic control

---

### **Module 2: Sensors and Perception**
*Addresses SLOs: 2, 3*
- Sensor types and characteristics
- Camera systems and image processing
- LIDAR and depth sensing
- Inertial measurement units (IMUs)
- Introduction to why multimodal sensing is relevant in robotics
- High-level overview of how different sensors complement each other
- Brief introduction to sensor fusion as a perception modality
- **Lab:** Sensor data collection and processing pipeline in ROS and OpenCV

---

### **Module 3: Introduction to Computer Vision and Image Processing**
*Addresses SLOs: 1, 2*
- Fundamentals of digital images and computer vision
- Image acquisition and preprocessing
- Feature detection and extraction: edges, corners, key points
- Image filtering and enhancement techniques
- Overview of object detection and recognition systems
- **Lab:** Loading, visualizing, and processing image data using OpenCV

---

### **Module 4: Robot Kinematics and Motion**
*Addresses SLOs: 2, 3*
- Forward and inverse kinematics
- Coordinate frames and transformations
- Joint space and Cartesian space representations
- Introduction to motion planning (conceptual)
- Compare kinematic representations with sensor feature representations
- **Suggested Lab:** Kinematic calculations using robotics toolboxes and visualization

---

### **Module 5: Actuators and Control Systems**
*Addresses SLOs: 3, 4*
- Actuator types and characteristics
- Motor control: servo, stepper, and DC motors
- Control system fundamentals: PID control
- Control challenges and system dynamics
- How sensor feedback systems provide data for control; challenges with real-world environments (noise, delays)
- **Lab:** Motor control implementation using microcontrollers and ROS

---

### **Module 6: Path Planning and Navigation**
*Addresses SLOs: 4*
- Introduction to path planning algorithms
- Grid-based planning
- Introduction to simultaneous localization and mapping (SLAM)
- Navigation in dynamic environments; obstacle avoidance and real-time planning
- **Lab:** Implementing path planning algorithms with visualization, extracting waypoints and trajectories

---

### **Module 7: Object Detection and Recognition**
*Addresses SLOs: 3, 4*
- Overview of object detection and recognition
- Techniques for object detection (YOLO, R-CNN)
- Applications in manipulation and navigation
- Recognition from multiple viewpoints and lighting conditions
- **Lab:** Implementing an object detection model with OpenCV, using pre-trained models

---

### **Module 8: Robot Learning and Behavior Classification**
*Addresses SLOs: 3, 4*
- Introduction to robot learning
- Feature extraction for behavior classification
- Common algorithms for behavior learning (reinforcement learning, imitation learning)
- Model evaluation and performance analysis
- Classification of robot behaviors (task recognition in manipulation)
- Common behavior patterns
- Behavior trees in real-world and industrial applications
- Use cases of behavior classification in autonomous robot operation
- **Lab:** Building a behavior classification model with scikit-learn; pre-trained behavior models with TensorFlow

---

### **Module 9: Localization and Mapping**
*Addresses SLOs: 3, 4*
- Introduction to robot localization
- Simultaneous Localization and Mapping (SLAM)
- Applications of SLAM in robotics
- SLAM with different sensor modalities (visual, LIDAR-based)
- **Lab:** Implementing SLAM algorithms with ROS, visualizing maps and trajectories

---

### **Module 10: Robot Operating System (ROS) and Integration**
*Addresses SLOs: 1, 3, 5*
- Fundamentals of ROS architecture
- Nodes, topics, services, and parameters
- Message passing and communication protocols
- Limitations of monolithic robot systems
- Introduction to distributed robotics systems (multi-robot, conceptual)
- Overview of robot middleware and integration platforms
- Ethical considerations and safety in robotic systems
- ROS in simulation and real robot deployment
- **Lab:** Implement a multi-node ROS system; explore robot simulation using Gazebo

---

### **Module 11: Human-Robot Interaction**
*Addresses SLOs: 3, 6*
- Introduction to human-robot interaction (HRI)
- Social robotics and collaborative systems
- Natural interfaces: gesture, voice, and visual interaction
- Evaluation of HRI systems
- Multi-modal interaction pipelines
- **Lab:** Using pre-trained interaction models, evaluating interaction quality

---

### **Module 12: Autonomous Systems and Decision Making**
*Addresses SLOs: 2, 6*
- Autonomous system architecture
- State estimation and sensor fusion
- Decision making and task planning
- Rule-based and learning-based autonomous systems
- Introduction to multi-agent systems (conceptual)
- Autonomous systems for mobile and manipulation tasks
- **Lab:** Build a rule-based or learning-based autonomous system for a robotics use case

---

### **Module 13: Robot Manipulation and Grasping**
*Addresses SLOs: 3, 6*
- Introduction to robot manipulation
- Grasp planning and execution
- Introduction to manipulation planning systems
- Manipulation of objects in unstructured environments
- **Lab:** Implementing grasp planning and simple manipulation with simulation and real robots

---

### **Module 14: Course Review and Modern Trends**
*Addresses SLOs: 1, 5*
- Review of all modules and key concepts
- Modern and multimodal robotics: vision, tactile, audio (overview)
- AI applications of multimodal robotics
- Robot learning and adaptation basics (overview)
- Responsible robotics: ethics, safety, privacy, and societal impact (summary)
- Review activities, Q&A, project troubleshooting, portfolio

---

### **Module 15: Final Project**
*Addresses SLOs: 6*
- Self-study class dedicated to finalizing the project
- Or Part 1 of student project presentations

---

### **Module 16: Final Project Submission**
*Addresses SLOs: 6*
- Final project due, or final exam
- **Portfolio Due**

---

## 🐕 Final Projects

Team 5 built two PiDog V2 projects for the final.

### PiDog Hallway Patrol

**Team 5:** Rich Fox, Sergio Sanchez, Brandon Matias

A SunFounder PiDog V2 patrols the hallway outside C145 on its own: it walks to a marker at the far end, turns around, and walks back home. On the way it stays near the middle of the hallway, stops for obstacles and people, steers around things in its path, warns people out loud, and photographs them. Every decision is logged so the results can be measured.

- **Project folder:** [PiDog Patrol](PiDog%20Patrol/)
- **Project README:** [PiDog Patrol/README.md](PiDog%20Patrol/README.md)
- **Technical report:** [PiDog_Hallway_Patrol_Technical_Report.md](PiDog%20Patrol/PiDog_Hallway_Patrol_Technical_Report.md)

**Results from 30 logged test runs:**

| Measure | Result |
|---|---|
| Reached the far marker | 7 runs |
| Full round trip | 2 runs (117 s and 140 s) |
| Typical distance when stopping for an obstacle | 43 cm (48 cm setting), compared to 17 cm with the old 30 cm setting |
| Times it tried to go around an obstacle | 17 |

**Tools:** Python, OpenCV (ArUco markers, face detection), SunFounder `pidog` and `vilib` libraries, CSV logging and analysis

### PiDog Cup Game

**Team 5:** Sergio Sanchez, Rich Fox, Brandon Matias

The PiDog plays the shell game. You say "Cup game," show it an orange peel (the "ball"), cover the peel with one of two blue cups, and shuffle the cups. When you ask "Where is the ball?", the dog walks to the cup it thinks hides the ball and stops 38 cm in front of it. When you lift the cup, it wags its tail if it was right or shakes its head if it missed. The camera and the microphone run at the same time, so the dog keeps tracking the cups while it listens.

- **Project folder:** [PiDog Cup Game](PiDog%20Cup%20Game/)
- **Project README:** [PiDog Cup Game/README.md](PiDog%20Cup%20Game/README.md)
- **Technical report:** [PiDog_Cup_Game_Technical_Report.pdf](PiDog%20Cup%20Game/PiDog_Cup_Game_Technical_Report.pdf)
- **Summary slides:** [PiDog_Cup_Game_Summary.pdf](PiDog%20Cup%20Game/PiDog_Cup_Game_Summary.pdf)
- **Demo video:** [Watch on Google Drive](https://drive.google.com/file/d/1P1zNa0neOT8rnreVYOp-BQlI2zKt8gq3/view?usp=drive_link)

**Tools:** Python, OpenCV (color tracking), SunFounder `pidog` and `vilib` libraries, SpeechRecognition (voice commands), espeak-ng (speech)

---

## 📂 Folder Structure

```
Robot Operating Sys & Platform/
├── README.md (This file)
├── MOD 00/   Module_00_Approved_Curriculum_README.md
├── MOD 01/   Assignment 1 (Rich and Sergio), Module 1 README
├── MOD 02/   Assignment 2
├── MOD 03/   Lab 3, Assignment 3 (Brandon), Group 5 presentation
├── MOD 05/   Lab 5
├── Journal 9 10.docx
├── Journal 11 12.docx
├── Journal 13.docx
├── PiDog Patrol/   Final project: code, README, technical report, test log
└── PiDog Cup Game/ Final project: code, README, technical report, summary slides
```

---

## 🛠️ Tools & Technologies You'll Use

| Tool | Purpose | Relevant Modules |
|---|---|---|
| **ROS (Robot Operating System)** | Robotics middleware — nodes, topics, services | 1, 2, 5, 9, 10 |
| **Gazebo** | Robot simulation environment | 1, 10 |
| **OpenCV** | Computer vision, image processing | 2, 3, 7 |
| **scikit-learn** | Machine learning for behavior classification | 8 |
| **TensorFlow** | Deep learning, pre-trained behavior models | 8 |
| **Pandas** | Data preparation and cleaning | General |
| **AutoGluon** | Automated ML | General |
| **YOLO / R-CNN** | Object detection architectures | 7 |
| **Robotics toolboxes** | Kinematic calculations and visualization | 4 |
| **Microcontrollers** | Motor control implementation | 5 |

---

## 📊 Course Progress Tracking

| Module | Topic | Status | Work | README |
|---|---|---|---|---|
| 1 | Introduction to Robotics & Autonomous Systems | ✅ Submitted | [A01](MOD%2001/A01_RichFox_ITAI_2374.docx) | [README](MOD%2001/Module_01_Introduction_Robotics_PiDog_README.md) |
| 2 | Sensors and Perception | ✅ Submitted | [A02](MOD%2002/A02_RichFox_ITAI_2374.docx) | — |
| 3 | Computer Vision and Image Processing | ✅ Submitted | [L03](MOD%2003/L03_RichFox_ITAI2374.docx), [Group 5 presentation](MOD%2003/Group5_A03_Presentation-1.pptx) | — |
| 4 | Robot Kinematics and Motion | ✅ Completed | — | — |
| 5 | Actuators and Control Systems | ✅ Submitted | [L05](MOD%2005/L05_RichFox_ITAI2374.docx) | — |
| 6 | Path Planning and Navigation | ✅ Completed | — | — |
| 7 | Object Detection and Recognition | ✅ Completed | — | — |
| 8 | Robot Learning and Behavior Classification | ✅ Completed | — | — |
| 9 | Localization and Mapping | ✅ Journal | [Journal 9–10](Journal%209%2010.docx) | — |
| 10 | ROS and Integration | ✅ Journal | [Journal 9–10](Journal%209%2010.docx) | — |
| 11 | Human-Robot Interaction | ✅ Journal | [Journal 11–12](Journal%2011%2012.docx) | — |
| 12 | Autonomous Systems and Decision Making | ✅ Journal | [Journal 11–12](Journal%2011%2012.docx) | — |
| 13 | Robot Manipulation and Grasping | ✅ Journal | [Journal 13](Journal%2013.docx) | — |
| 14 | Course Review and Modern Trends | ✅ Completed | — | — |
| 15 | Final Project (Part 1) | ✅ Complete | [PiDog Patrol](PiDog%20Patrol/), [PiDog Cup Game](PiDog%20Cup%20Game/) | [Patrol](PiDog%20Patrol/README.md), [Cup Game](PiDog%20Cup%20Game/README.md) |
| 16 | Final Project Submission | ✅ Complete | [Patrol report](PiDog%20Patrol/PiDog_Hallway_Patrol_Technical_Report.md), [Cup Game report](PiDog%20Cup%20Game/PiDog_Cup_Game_Technical_Report.pdf) | — |

---

## 💼 Career Context — Why This Course Matters

**AI is now a core capability across nearly every industry** — healthcare, manufacturing, energy, logistics, finance, retail, government, and education. This course builds toward the **Associate of Applied Science (AAS) in Artificial Intelligence & Robotics**, an applied workforce degree for entry-level and early-career AI roles.

---

## 🎓 Instructor & Contact Information

**Sitaram Ayyagari**
📧 sitaram.ayyagari@hccs.edu (via Canvas Inbox preferred)
📅 Response time: ~48 hours for email and grading

**Background:** Bachelor's in Electronics and Communications, Master's in Electronic Instrumentation, MBA in Global Management. Career includes IBM (TISL), SHV Energy, NCR Corporation, HCL Corp, Dresser-Rand, Siemens, Atos — spanning product development, project management, and program management, with experience in business applications, dashboards, AI products, and chatbots.

**Department Chair (for escalated concerns):**
Liene Joshua Lo — liene.lo@hccs.edu | 713-718-2279 | Office: C.152


---

## 🔗 Navigation

- [← Back to Portfolio Home](../README.md)
- [Computer Vision Course](../Computer%20Vision/README.md)
- [Machine Learning Course](../Machine%20Learning/README.md)
- [Natural Language Processing Course](../Natural%20Language%20Processing/README.md)

---

**Welcome to Robotics and Autonomous Systems!** 🤖

From sensors and perception to kinematics, control, SLAM, and human-robot interaction — this course brings together everything from your AI journey into physical, embodied systems. Let's build something that moves in the real world.

---

*Status: Course complete | Final projects: PiDog Hallway Patrol and PiDog Cup Game*
