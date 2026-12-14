"""The 20 catalogue books. Loaded once, only when the books table is empty."""

# (title, author, category, slug, description, color, icon, price EGP)
BOOKS = [
    # Programming
    ("Clean Code", "Robert C. Martin", "Programming", "programming",
     "Learn to write clean, readable, maintainable code.", "#6c4ab6", "💻", 150),
    ("Introduction to Algorithms", "Thomas H. Cormen", "Programming", "programming",
     "Learn algorithms and problem-solving techniques.", "#4a6fb6", "🧮", 250),
    ("The Pragmatic Programmer", "Andrew Hunt & David Thomas", "Programming", "programming",
     "Practical advice for becoming a better software craftsman.", "#8a4ab6", "🛠️", 180),
    ("Design Patterns", "Erich Gamma et al.", "Programming", "programming",
     "Reusable solutions to common object-oriented design problems.", "#b64a8a", "🧩", 200),
    # AI
    ("Artificial Intelligence: A Modern Approach", "Stuart Russell & Peter Norvig", "AI",
     "artificial-intelligence", "Explore intelligent systems and AI fundamentals.", "#2e8b8b", "🤖", 300),
    ("Deep Learning", "Ian Goodfellow", "AI", "artificial-intelligence",
     "Learn about neural networks and deep learning.", "#3a7bd5", "🧠", 280),
    ("Hands-On Machine Learning", "Aurélien Géron", "AI", "artificial-intelligence",
     "Build intelligent systems with Scikit-Learn, Keras and TensorFlow.", "#d5733a", "📈", 260),
    # Design
    ("The Design of Everyday Things", "Don Norman", "Design", "design",
     "Understand the principles of user-centered design.", "#e67e22", "🎨", 140),
    ("Don't Make Me Think", "Steve Krug", "Design", "design",
     "A common-sense approach to web usability.", "#c0392b", "🖱️", 120),
    ("Refactoring UI", "Adam Wathan & Steve Schoger", "Design", "design",
     "Practical design tactics for developers.", "#16a085", "✏️", 160),
    # Data Science
    ("Python for Data Analysis", "Wes McKinney", "Data Science", "data-science",
     "Data wrangling with pandas, NumPy and Jupyter.", "#27ae60", "🐍", 220),
    ("Data Science from Scratch", "Joel Grus", "Data Science", "data-science",
     "First principles of data science using Python.", "#2980b9", "📊", 190),
    ("Storytelling with Data", "Cole Nussbaumer Knaflic", "Data Science", "data-science",
     "A data visualization guide for business professionals.", "#8e44ad", "📉", 170),
    # Business
    ("The Lean Startup", "Eric Ries", "Business", "business",
     "Discover ideas for building and testing businesses.", "#f39c12", "🚀", 150),
    ("Zero to One", "Peter Thiel", "Business", "business",
     "Notes on startups, or how to build the future.", "#34495e", "💡", 140),
    ("The Innovator's Dilemma", "Clayton M. Christensen", "Business", "business",
     "Why great companies fail when new technologies emerge.", "#7f8c8d", "🏢", 160),
    # Technology
    ("Designing Data-Intensive Applications", "Martin Kleppmann", "Technology", "technology",
     "The big ideas behind reliable, scalable, maintainable systems.", "#1abc9c", "🗄️", 320),
    ("The Phoenix Project", "Gene Kim, Kevin Behr & George Spafford", "Technology", "technology",
     "A novel about IT, DevOps and helping your business win.", "#e74c3c", "🔥", 130),
    ("Computer Networking: A Top-Down Approach", "James Kurose & Keith Ross", "Technology",
     "technology", "Networking concepts from the application layer down.", "#3498db", "🌐", 270),
    ("Code: The Hidden Language of Computer Hardware and Software", "Charles Petzold",
     "Technology", "technology", "How computers really work, from simple signals to software.",
     "#9b59b6", "⚙️", 175),
]


def seed_books(db):
    if db.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO books (title, author, category, category_slug, description,"
            " color, icon, price) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            BOOKS,
        )
        db.commit()
