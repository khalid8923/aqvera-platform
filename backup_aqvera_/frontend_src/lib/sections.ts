export const ACADEMIC_SECTIONS = [
  {
    id: "mathematics",
    label: "Mathematics & Statistics",
    domain: "mathematics",
    description: "Foundations of mathematics, calculus, algebra, statistics, and quantitative reasoning.",
  },
  {
    id: "programming",
    label: "Programming & Computer Science",
    domain: "computer_science",
    description: "Algorithms, data structures, software engineering, and programming fundamentals.",
  },
  {
    id: "languages",
    label: "Languages",
    domain: "languages",
    description: "Language learning, grammar, vocabulary, reading comprehension, and linguistics.",
  },
  {
    id: "natural-sciences",
    label: "Natural Sciences",
    domain: "natural_sciences",
    description: "Physics, chemistry, biology, and scientific reasoning.",
  },
  {
    id: "humanities",
    label: "Humanities & Social Sciences",
    domain: "humanities",
    description: "History, philosophy, literature, economics, psychology, and social studies.",
  },
  {
    id: "statistics",
    label: "Statistics & Probability",
    domain: "statistics",
    description: "Probability theory, distributions, statistical inference, and data analysis.",
  },
  {
    id: "physics",
    label: "Physics",
    domain: "physics",
    description: "Mechanics, thermodynamics, electromagnetism, and modern physics.",
  },
  {
    id: "chemistry",
    label: "Chemistry",
    domain: "chemistry",
    description: "Atomic structure, chemical reactions, bonding, and stoichiometry.",
  },
  {
    id: "biology",
    label: "Biology & Life Sciences",
    domain: "biology",
    description: "Cell biology, genetics, ecosystems, and life systems.",
  },
  {
    id: "medicine",
    label: "Medicine & Health Sciences",
    domain: "medicine",
    description: "Academic anatomy, terminology, and health sciences learning.",
  },
  {
    id: "engineering",
    label: "Engineering & Technology",
    domain: "engineering",
    description: "Engineering principles, technology, and applied sciences.",
  },
  {
    id: "history",
    label: "History",
    domain: "history",
    description: "Civilizations, events, historical analysis, and historiography.",
  },
  {
    id: "geography",
    label: "Geography & Earth Sciences",
    domain: "geography",
    description: "Maps, climate, geology, and spatial analysis.",
  },
  {
    id: "arabic-language",
    label: "Arabic Language",
    domain: "arabic",
    description: "Arabic grammar, vocabulary, reading, and composition.",
  },
  {
    id: "english-language",
    label: "English Language",
    domain: "english",
    description: "English grammar, composition, rhetoric, and academic writing.",
  },
  {
    id: "other-languages",
    label: "Other Languages",
    domain: "other_languages",
    description: "World languages beyond Arabic and English.",
  },
  {
    id: "literature",
    label: "Literature & Writing",
    domain: "literature",
    description: "Literary analysis, creative writing, and text interpretation.",
  },
  {
    id: "philosophy",
    label: "Philosophy & Logic",
    domain: "philosophy",
    description: "Ethics, logic, critical thinking, and major philosophers.",
  },
  {
    id: "psychology",
    label: "Psychology",
    domain: "psychology",
    description: "Mind, behavior, mental processes, and psychological science.",
  },
  {
    id: "sociology",
    label: "Sociology & Anthropology",
    domain: "sociology",
    description: "Society, culture, social institutions, and human behavior.",
  },
  {
    id: "political-science",
    label: "Political Science & Civics",
    domain: "political_science",
    description: "Government, politics, civic engagement, and public policy.",
  },
  {
    id: "economics",
    label: "Economics",
    domain: "economics",
    description: "Economic theory, markets, and financial systems.",
  },
  {
    id: "business",
    label: "Business & Management",
    domain: "business",
    description: "Business principles, management, and organizational behavior.",
  },
  {
    id: "accounting",
    label: "Accounting & Finance",
    domain: "accounting",
    description: "Financial accounting, bookkeeping, and finance principles.",
  },
  {
    id: "sports-science",
    label: "Sports Science & Physical Education",
    domain: "sports_science",
    description: "Training theory, biomechanics, and exercise science.",
  },
] as const;

export type AcademicSection = (typeof ACADEMIC_SECTIONS)[number];

export const FEATURED_SECTIONS = ACADEMIC_SECTIONS.slice(0, 5);

export function getSectionById(id: string): AcademicSection | undefined {
  return ACADEMIC_SECTIONS.find((section) => section.id === id);
}

export function getSectionByDomain(domain: string): AcademicSection | undefined {
  return ACADEMIC_SECTIONS.find((section) => section.domain === domain);
}

export interface SectionTopic {
  label: string;
  description: string;
}

export const SECTION_TOPICS: Record<string, SectionTopic[]> = {
  mathematics: [
    { label: "Calculus", description: "Limits, derivatives, integrals, and sequences." },
    { label: "Algebra", description: "Equations, functions, matrices, and linear systems." },
    { label: "Geometry", description: "Euclidean geometry, proofs, and coordinate systems." },
    { label: "Discrete Mathematics", description: "Logic, sets, combinatorics, and graph theory." },
  ],
  programming: [
    { label: "Programming Fundamentals", description: "Control flow, functions, and data types." },
    { label: "Data Structures", description: "Lists, trees, hash tables, and graphs." },
    { label: "Algorithms", description: "Sorting, searching, complexity, and algorithm design." },
    { label: "Software Engineering", description: "Testing, version control, and maintainable code." },
  ],
  languages: [
    { label: "Grammar", description: "Sentence structure, syntax, and usage rules." },
    { label: "Vocabulary", description: "Words, expressions, and contextual meaning." },
    { label: "Reading Comprehension", description: "Understanding and interpreting written texts." },
    { label: "Writing", description: "Composition, style, and academic writing." },
  ],
  "natural-sciences": [
    { label: "Scientific Method", description: "Hypotheses, experiments, and evidence." },
    { label: "Matter and Energy", description: "Physical and chemical properties of systems." },
    { label: "Life Systems", description: "Cells, organisms, and ecosystems." },
    { label: "Earth and Space", description: "Geological, atmospheric, and astronomical processes." },
  ],
  humanities: [
    { label: "Historical Analysis", description: "Sources, chronology, and interpretation." },
    { label: "Philosophy", description: "Arguments, ethics, and critical reasoning." },
    { label: "Literature", description: "Close reading, themes, and literary context." },
    { label: "Social Systems", description: "Institutions, culture, and society." },
  ],
  statistics: [
    { label: "Descriptive Statistics", description: "Summarizing and visualizing data." },
    { label: "Probability", description: "Random variables, distributions, and expected value." },
    { label: "Inference", description: "Estimation, confidence intervals, and hypothesis tests." },
    { label: "Regression", description: "Relationships between variables and model fit." },
  ],
  physics: [
    { label: "Mechanics", description: "Motion, forces, energy, and momentum." },
    { label: "Thermodynamics", description: "Heat, work, entropy, and thermal systems." },
    { label: "Electromagnetism", description: "Electric fields, circuits, and magnetic forces." },
    { label: "Modern Physics", description: "Relativity, quantum concepts, and atomic models." },
  ],
  chemistry: [
    { label: "Atomic Structure", description: "Atoms, electron configuration, and periodicity." },
    { label: "Bonding", description: "Ionic, covalent, and intermolecular interactions." },
    { label: "Reactions", description: "Stoichiometry, equilibrium, and reaction types." },
    { label: "Organic Chemistry", description: "Carbon compounds, functional groups, and mechanisms." },
  ],
  biology: [
    { label: "Cell Biology", description: "Cell structure, division, and transport." },
    { label: "Genetics", description: "Inheritance, DNA, and gene expression." },
    { label: "Ecology", description: "Populations, ecosystems, and biodiversity." },
    { label: "Physiology", description: "Organ systems and biological regulation." },
  ],
  medicine: [
    { label: "Anatomy", description: "Structural organization of the human body." },
    { label: "Physiology", description: "How body systems function and interact." },
    { label: "Medical Terminology", description: "Clinical vocabulary and word roots." },
    { label: "Public Health", description: "Population health, prevention, and epidemiology." },
  ],
  engineering: [
    { label: "Engineering Mechanics", description: "Statics, dynamics, and material behavior." },
    { label: "Electrical Systems", description: "Circuits, signals, and control." },
    { label: "Thermal Systems", description: "Energy conversion and heat transfer." },
    { label: "Design and Analysis", description: "Requirements, modeling, and trade-offs." },
  ],
  history: [
    { label: "Ancient History", description: "Early civilizations and classical societies." },
    { label: "Modern History", description: "Revolutions, states, and global change." },
    { label: "World History", description: "Cross-cultural exchange and global connections." },
    { label: "Historiography", description: "Methods, sources, and historical debate." },
  ],
  geography: [
    { label: "Physical Geography", description: "Landforms, climate, and natural processes." },
    { label: "Human Geography", description: "Population, migration, and settlement." },
    { label: "Cartography", description: "Maps, scale, and spatial representation." },
    { label: "Environmental Systems", description: "Resources, sustainability, and change." },
  ],
  "arabic-language": [
    { label: "Grammar", description: "Sentence structure, case, and morphology." },
    { label: "Vocabulary", description: "Everyday and academic word knowledge." },
    { label: "Reading", description: "Comprehension of classical and modern texts." },
    { label: "Composition", description: "Clear and organized Arabic writing." },
  ],
  "english-language": [
    { label: "Grammar", description: "Tense, syntax, and usage." },
    { label: "Academic Writing", description: "Structure, argument, and citation." },
    { label: "Reading", description: "Comprehension and critical reading." },
    { label: "Speaking", description: "Fluency, pronunciation, and discussion." },
  ],
  "other-languages": [
    { label: "Conversation", description: "Everyday speaking and listening." },
    { label: "Grammar", description: "Sentence patterns and usage." },
    { label: "Vocabulary", description: "Thematic word knowledge." },
    { label: "Culture", description: "Context, customs, and communication norms." },
  ],
  literature: [
    { label: "Literary Analysis", description: "Theme, structure, and close reading." },
    { label: "Poetry", description: "Form, imagery, and interpretation." },
    { label: "Creative Writing", description: "Fiction, nonfiction, and revision." },
    { label: "World Literature", description: "Texts across cultures and periods." },
  ],
  philosophy: [
    { label: "Logic", description: "Arguments, validity, and reasoning." },
    { label: "Ethics", description: "Moral theories and applied dilemmas." },
    { label: "Epistemology", description: "Knowledge, belief, and justification." },
    { label: "History of Philosophy", description: "Major thinkers and traditions." },
  ],
  psychology: [
    { label: "Cognitive Psychology", description: "Memory, attention, and reasoning." },
    { label: "Developmental Psychology", description: "Change across the lifespan." },
    { label: "Social Psychology", description: "Groups, influence, and interaction." },
    { label: "Research Methods", description: "Design, measurement, and statistics." },
  ],
  sociology: [
    { label: "Social Theory", description: "Classical and contemporary perspectives." },
    { label: "Culture and Society", description: "Norms, identity, and institutions." },
    { label: "Research Methods", description: "Qualitative and quantitative inquiry." },
    { label: "Social Change", description: "Movements, inequality, and globalization." },
  ],
  "political-science": [
    { label: "Government", description: "Constitutions, branches, and institutions." },
    { label: "Political Theory", description: "Power, justice, and the state." },
    { label: "Comparative Politics", description: "Systems and institutions across countries." },
    { label: "Public Policy", description: "Policy design, implementation, and evaluation." },
  ],
  economics: [
    { label: "Microeconomics", description: "Markets, incentives, and consumer choice." },
    { label: "Macroeconomics", description: "Growth, inflation, and fiscal policy." },
    { label: "Development Economics", description: "Poverty, institutions, and growth." },
    { label: "Econometrics", description: "Statistical methods for economic data." },
  ],
  business: [
    { label: "Management", description: "Organizations, teams, and strategy." },
    { label: "Marketing", description: "Customers, value, and communication." },
    { label: "Finance", description: "Capital, risk, and financial decisions." },
    { label: "Entrepreneurship", description: "Opportunity, validation, and venture design." },
  ],
  accounting: [
    { label: "Financial Accounting", description: "Statements, transactions, and reporting." },
    { label: "Managerial Accounting", description: "Costing, budgeting, and decisions." },
    { label: "Auditing", description: "Assurance, controls, and evidence." },
    { label: "Taxation", description: "Tax principles and compliance." },
  ],
  "sports-science": [
    { label: "Exercise Physiology", description: "Body systems during physical activity." },
    { label: "Biomechanics", description: "Movement mechanics and technique." },
    { label: "Training Theory", description: "Program design and adaptation." },
    { label: "Nutrition", description: "Energy, nutrients, and performance." },
  ],
};

export function getSectionTopics(id: string): SectionTopic[] {
  return SECTION_TOPICS[id] ?? [];
}
