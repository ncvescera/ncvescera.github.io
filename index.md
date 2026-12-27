---
layout: home
permalink: /
nav_label: Home
nav_order: 1
heading: I study how to make trained models forget.
---

I am a third-year PhD student{% if site.affiliation %} at {{ site.affiliation }}{% endif %}. My research is on **machine unlearning**: removing the influence of chosen data from a model that has already been trained, while keeping everything else it does well.

## Machine unlearning

A trained model sometimes has to stop relying on part of its training data, for example because that data is private, copyrighted or wrong. The most reliable fix is to train the model again without it, which is often too expensive. Machine unlearning looks for a cheaper way to reach a similar result.

The difficulty is that forgetting and remembering compete. Forget too aggressively and the model gets worse at its other tasks. Forget too little and the data still shows. With my team, I treat unlearning as a **multi-objective optimization** problem, where the two goals stay separate and we search for the best trade-offs between them.

We are developing an unlearning algorithm based on this idea, using evolutionary multi-objective optimization. Searching over every parameter of a model would be impractical, so we select parameters from some of its layers and restrict the search to a low-rank (LoRA) space.

## Quantum computing

I have also worked on quantum computing with one of my co-authors. It is a second line of research next to my main topic. We design variational quantum algorithms for the traveling salesman problem: finding the shortest route that visits every city once and returns to the start.

## Code and free software

I write in Python and I am learning Go. I like free and open source software, and my own system runs Gentoo Linux. I also love administering machines, from servers to Docker containers. Some of my code is on the [Projects]({{ '/projects/' | relative_url }}) page.
