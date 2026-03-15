"""
Generate demo data for Smart Classroom System.
Creates sample lecture materials for testing.
"""

import os
from pathlib import Path


def create_demo_data():
    """Create sample course materials."""
    
    data_dir = Path("data/course_materials")
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # Sample lecture 1: Introduction to Machine Learning
    ml_lecture = """
# Introduction to Machine Learning

## What is Machine Learning?

Machine Learning (ML) is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed. It focuses on the development of computer programs that can access data and use it to learn for themselves.

## Types of Machine Learning

### 1. Supervised Learning
In supervised learning, the algorithm learns from labeled training data. The model is trained on a dataset where the correct output is already known. Examples include:
- Classification (e.g., spam detection, image recognition)
- Regression (e.g., price prediction, weather forecasting)

### 2. Unsupervised Learning
Unsupervised learning works with unlabeled data. The algorithm tries to find patterns and relationships in the data without predefined categories. Examples include:
- Clustering (e.g., customer segmentation)
- Dimensionality reduction (e.g., PCA)

### 3. Reinforcement Learning
The algorithm learns through trial and error, receiving rewards or penalties for actions. It's commonly used in:
- Game playing (e.g., AlphaGo)
- Robotics
- Autonomous vehicles

## Key Concepts

### Features and Labels
- **Features**: Input variables used to make predictions
- **Labels**: Output variables we want to predict

### Training and Testing
- **Training Set**: Data used to train the model
- **Test Set**: Data used to evaluate model performance
- **Validation Set**: Data used to tune hyperparameters

### Overfitting and Underfitting
- **Overfitting**: Model performs well on training data but poorly on new data
- **Underfitting**: Model is too simple and performs poorly on both training and test data

## Common Algorithms

1. **Linear Regression**: Predicts continuous values
2. **Logistic Regression**: Binary classification
3. **Decision Trees**: Tree-based classification and regression
4. **Random Forests**: Ensemble of decision trees
5. **Support Vector Machines (SVM)**: Finds optimal decision boundary
6. **Neural Networks**: Inspired by biological neurons
7. **K-Nearest Neighbors (KNN)**: Classification based on proximity

## Applications

Machine learning is used in various domains:
- Healthcare: Disease diagnosis, drug discovery
- Finance: Fraud detection, algorithmic trading
- E-commerce: Recommendation systems
- Transportation: Autonomous vehicles
- Natural Language Processing: Chatbots, translation

## Conclusion

Machine learning is transforming how we solve complex problems. Understanding its fundamentals is essential for anyone working in data science or AI.
"""
    
    # Sample lecture 2: Python Programming Basics
    python_lecture = """
# Python Programming Fundamentals

## Introduction to Python

Python is a high-level, interpreted programming language known for its simplicity and readability. Created by Guido van Rossum in 1991, it has become one of the most popular programming languages.

## Basic Syntax

### Variables and Data Types

Python supports several data types:
- **Integers**: Whole numbers (e.g., 42, -17)
- **Floats**: Decimal numbers (e.g., 3.14, -0.5)
- **Strings**: Text data (e.g., "Hello, World!")
- **Booleans**: True or False values
- **Lists**: Ordered collections [1, 2, 3]
- **Dictionaries**: Key-value pairs {"name": "John", "age": 30}

### Control Flow

#### If Statements
```python
if condition:
    # code block
elif another_condition:
    # code block
else:
    # code block
```

#### Loops
```python
# For loop
for item in collection:
    # process item

# While loop
while condition:
    # code block
```

## Functions

Functions are reusable blocks of code:

```python
def function_name(parameters):
    # function body
    return result
```

## Object-Oriented Programming

Python supports OOP with classes:

```python
class ClassName:
    def __init__(self, parameters):
        self.attribute = value
    
    def method(self):
        # method body
```

## Important Libraries

1. **NumPy**: Numerical computing
2. **Pandas**: Data manipulation and analysis
3. **Matplotlib**: Data visualization
4. **Scikit-learn**: Machine learning
5. **TensorFlow/PyTorch**: Deep learning

## Best Practices

- Use meaningful variable names
- Follow PEP 8 style guide
- Write docstrings for functions
- Handle exceptions properly
- Use virtual environments

## Conclusion

Python's simplicity and powerful libraries make it ideal for beginners and experts alike.
"""
    
    # Sample lecture 3: Data Structures
    ds_lecture = """
# Data Structures and Algorithms

## Introduction

Data structures are ways of organizing and storing data to enable efficient access and modification. Choosing the right data structure is crucial for writing efficient programs.

## Arrays and Lists

### Arrays
- Fixed-size, contiguous memory allocation
- Fast access by index: O(1)
- Insertion/deletion can be slow: O(n)

### Dynamic Arrays (Lists in Python)
- Resizable arrays
- Amortized O(1) append operation
- Random access: O(1)

## Linked Lists

### Singly Linked List
- Each node contains data and a reference to the next node
- Efficient insertion/deletion: O(1) if position known
- Sequential access: O(n)

### Doubly Linked List
- Nodes have references to both next and previous nodes
- Bidirectional traversal

## Stacks and Queues

### Stack (LIFO - Last In, First Out)
Operations:
- Push: Add element to top
- Pop: Remove element from top
- Peek: View top element

### Queue (FIFO - First In, First Out)
Operations:
- Enqueue: Add element to rear
- Dequeue: Remove element from front

## Trees

### Binary Trees
- Each node has at most two children
- Used for hierarchical data

### Binary Search Trees (BST)
- Left subtree contains smaller values
- Right subtree contains larger values
- Search, insert, delete: O(log n) average case

### Balanced Trees
- AVL Trees
- Red-Black Trees
- Maintain balance for guaranteed O(log n) operations

## Hash Tables

- Key-value pair storage
- Average O(1) for insert, delete, search
- Uses hash function to compute index
- Collision handling: chaining or open addressing

## Graphs

### Representations
- Adjacency Matrix: 2D array
- Adjacency List: Array of lists

### Traversal Algorithms
- Depth-First Search (DFS)
- Breadth-First Search (BFS)

## Algorithm Complexity

### Time Complexity
- O(1): Constant time
- O(log n): Logarithmic time
- O(n): Linear time
- O(n log n): Linearithmic time
- O(n²): Quadratic time

### Space Complexity
Amount of memory used by an algorithm

## Sorting Algorithms

1. **Bubble Sort**: O(n²) - Simple but inefficient
2. **Selection Sort**: O(n²) - Finds minimum repeatedly
3. **Insertion Sort**: O(n²) - Builds sorted array incrementally
4. **Merge Sort**: O(n log n) - Divide and conquer
5. **Quick Sort**: O(n log n) average - Partition-based
6. **Heap Sort**: O(n log n) - Uses heap data structure

## Conclusion

Understanding data structures and algorithms is fundamental to computer science and software engineering. They enable us to write efficient, scalable code.
"""
    
    # Write files
    files = {
        "machine_learning_intro.txt": ml_lecture,
        "python_fundamentals.txt": python_lecture,
        "data_structures.txt": ds_lecture
    }
    
    for filename, content in files.items():
        filepath = data_dir / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Created: {filepath}")
    
    print(f"\n🎉 Demo data created successfully in {data_dir}")
    print("\nNext steps:")
    print("1. Run ingestion: python backend/rag/ingest.py --source data/course_materials")
    print("2. Start backend: python backend/main.py")
    print("3. Start frontend: streamlit run frontend/streamlit_app.py")


if __name__ == "__main__":
    create_demo_data()
