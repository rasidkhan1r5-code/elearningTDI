"""
Seed demo data for first startup.
Creates admin user, sample learners, courses with modules, lessons, and quizzes.
"""
from passlib.hash import bcrypt
from models.user import User, UserRole
from models.course import Course, Module, Lesson, Category, CourseStatus
from models.quiz import Quiz, Question, Answer


def seed_demo_data(db):
    """Populate the database with demonstration data."""

    # ── Users ──────────────────────────────────────────────
    admin = User(
        email="admin@entreprise.fr",
        password_hash=bcrypt.hash("admin123"),
        first_name="Marie",
        last_name="Dupont",
        avatar_url="https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&q=80&w=150",
        role=UserRole.ADMIN,
        is_active=True
    )
    learner1 = User(
        email="jean@entreprise.fr",
        password_hash=bcrypt.hash("apprenant123"),
        first_name="Jean",
        last_name="Martin",
        avatar_url="https://images.unsplash.com/photo-1599566150163-29194dcaad36?auto=format&fit=crop&q=80&w=150",
        role=UserRole.LEARNER,
        is_active=True
    )
    learner2 = User(
        email="sophie@entreprise.fr",
        password_hash=bcrypt.hash("apprenant123"),
        first_name="Sophie",
        last_name="Bernard",
        role=UserRole.LEARNER,
        is_active=True
    )
    learner3 = User(
        email="lucas@entreprise.fr",
        password_hash=bcrypt.hash("apprenant123"),
        first_name="Lucas",
        last_name="Petit",
        avatar_url="https://images.unsplash.com/photo-1570295999919-56ceb5ecca61?auto=format&fit=crop&q=80&w=150",
        role=UserRole.LEARNER,
        is_active=True
    )
    db.add_all([admin, learner1, learner2, learner3])
    db.flush()

    # ── Categories ──────────────────────────────────────────────
    cat_produits = Category(name="Produits")
    cat_services = Category(name="Services")
    cat_procedures = Category(name="Procédures internes")
    db.add_all([cat_produits, cat_services, cat_procedures])
    db.flush()

    # ── Course 1: Product Knowledge ───────────────────────
    course1 = Course(
        title="Maîtriser notre Gamme de Produits",
        description="Formation complète sur l'ensemble de nos produits phares. Apprenez les caractéristiques, avantages concurrentiels et arguments de vente de chaque produit de notre catalogue.",
        category_id=cat_produits.id,
        status=CourseStatus.PUBLISHED,
        duration_minutes=120,
        accent_color="#3498db",
        cover_image_url="https://images.unsplash.com/photo-1542744173-8e7e53415bb0?auto=format&fit=crop&q=80&w=800"
    )
    db.add(course1)
    db.flush()

    # Module 1.1
    mod1_1 = Module(
        course_id=course1.id,
        title="Introduction à notre catalogue",
        description="Vue d'ensemble de notre gamme de produits et positionnement marché.",
        order=1
    )
    db.add(mod1_1)
    db.flush()

    lesson1_1_1 = Lesson(
        module_id=mod1_1.id,
        title="Notre histoire et nos valeurs",
        content="""<h2>Bienvenue dans cette formation</h2>
<p>Depuis sa création en 2010, notre entreprise s'est imposée comme un acteur majeur de la distribution de solutions innovantes pour les professionnels.</p>
<h3>Nos valeurs fondatrices</h3>
<ul>
    <li><strong>Innovation</strong> — Nous proposons toujours les dernières technologies</li>
    <li><strong>Qualité</strong> — Chaque produit est rigoureusement testé</li>
    <li><strong>Proximité</strong> — Un accompagnement personnalisé pour chaque client</li>
    <li><strong>Durabilité</strong> — Des solutions respectueuses de l'environnement</li>
</ul>
<p>Au fil de cette formation, vous découvrirez en détail chacune de nos gammes de produits, leurs spécificités techniques et les arguments commerciaux associés.</p>
<blockquote>
    <p>💡 <strong>Conseil :</strong> Prenez des notes au fur et à mesure. Un quiz vous attend à la fin de chaque module pour valider vos acquis.</p>
</blockquote>""",
        order=1
    )
    lesson1_1_2 = Lesson(
        module_id=mod1_1.id,
        title="Positionnement et segments de marché",
        content="""<h2>Notre positionnement marché</h2>
<p>Nous intervenons sur <strong>3 segments de marché</strong> principaux, chacun avec des besoins spécifiques :</p>
<h3>1. Segment Entreprises (B2B)</h3>
<p>Solutions professionnelles haut de gamme pour les entreprises de toutes tailles. Ce segment représente 60% de notre chiffre d'affaires.</p>
<h3>2. Segment PME / TPE</h3>
<p>Offres adaptées aux budgets et besoins des petites structures, avec un excellent rapport qualité-prix.</p>
<h3>3. Segment Collectivités</h3>
<p>Solutions sur-mesure pour les administrations et établissements publics, conformes aux exigences réglementaires.</p>
<h3>Notre avantage concurrentiel</h3>
<p>Ce qui nous distingue de la concurrence :</p>
<ul>
    <li>Un SAV réactif sous 24h</li>
    <li>Une garantie étendue de 3 ans sur tous nos produits</li>
    <li>Un programme de formation continue pour nos partenaires</li>
    <li>Des certifications ISO 9001 et ISO 14001</li>
</ul>""",
        order=2
    )
    db.add_all([lesson1_1_1, lesson1_1_2])
    db.flush()

    quiz1_1 = Quiz(
        module_id=mod1_1.id,
        title="Quiz — Introduction au catalogue",
        passing_score=70.0
    )
    db.add(quiz1_1)
    db.flush()

    q1 = Question(quiz_id=quiz1_1.id, text="En quelle année notre entreprise a-t-elle été créée ?", explanation="L'entreprise a été fondée en 2010, comme mentionné dans la leçon d'introduction.", order=1)
    db.add(q1)
    db.flush()
    db.add_all([
        Answer(question_id=q1.id, text="2005", is_correct=False),
        Answer(question_id=q1.id, text="2010", is_correct=True),
        Answer(question_id=q1.id, text="2015", is_correct=False),
        Answer(question_id=q1.id, text="2018", is_correct=False),
    ])

    q2 = Question(quiz_id=quiz1_1.id, text="Quel segment représente 60% de notre chiffre d'affaires ?", explanation="Le segment Entreprises (B2B) représente 60% du CA.", order=2)
    db.add(q2)
    db.flush()
    db.add_all([
        Answer(question_id=q2.id, text="PME / TPE", is_correct=False),
        Answer(question_id=q2.id, text="Collectivités", is_correct=False),
        Answer(question_id=q2.id, text="Entreprises (B2B)", is_correct=True),
        Answer(question_id=q2.id, text="Particuliers", is_correct=False),
    ])

    q3 = Question(quiz_id=quiz1_1.id, text="Quelle est la durée de notre garantie standard ?", explanation="Tous nos produits bénéficient d'une garantie étendue de 3 ans.", order=3)
    db.add(q3)
    db.flush()
    db.add_all([
        Answer(question_id=q3.id, text="1 an", is_correct=False),
        Answer(question_id=q3.id, text="2 ans", is_correct=False),
        Answer(question_id=q3.id, text="3 ans", is_correct=True),
        Answer(question_id=q3.id, text="5 ans", is_correct=False),
    ])

    # Module 1.2
    mod1_2 = Module(
        course_id=course1.id,
        title="Gamme de produits Premium",
        description="Découverte détaillée de notre gamme haut de gamme.",
        order=2
    )
    db.add(mod1_2)
    db.flush()

    lesson1_2_1 = Lesson(
        module_id=mod1_2.id,
        title="Caractéristiques de la gamme Premium",
        content="""<h2>La Gamme Premium</h2>
<p>Notre gamme Premium est conçue pour répondre aux exigences les plus élevées de nos clients professionnels.</p>
<h3>Caractéristiques clés</h3>
<ul>
    <li><strong>Matériaux haute qualité</strong> — Aluminium aéronautique et composants certifiés</li>
    <li><strong>Performance</strong> — Rendement supérieur de 40% par rapport à la gamme standard</li>
    <li><strong>Design</strong> — Finitions soignées adaptées aux environnements professionnels exigeants</li>
    <li><strong>Connectivité</strong> — Compatible IoT avec monitoring à distance</li>
</ul>
<h3>Références phares</h3>
<table>
    <tr><th>Référence</th><th>Description</th><th>Prix public HT</th></tr>
    <tr><td>PRE-001</td><td>Solution intégrée Pro</td><td>2 490 €</td></tr>
    <tr><td>PRE-002</td><td>Module d'extension avancé</td><td>890 €</td></tr>
    <tr><td>PRE-003</td><td>Pack maintenance 3 ans</td><td>1 200 €</td></tr>
</table>""",
        order=1
    )
    lesson1_2_2 = Lesson(
        module_id=mod1_2.id,
        title="Arguments de vente Premium",
        content="""<h2>Comment vendre la gamme Premium</h2>
<p>Pour convaincre vos clients d'opter pour la gamme Premium, appuyez-vous sur ces arguments :</p>
<h3>ROI démontré</h3>
<p>Malgré un investissement initial plus élevé, le coût total de possession (TCO) sur 5 ans est <strong>25% inférieur</strong> à celui de solutions concurrentes.</p>
<h3>Témoignages clients</h3>
<blockquote>
    <p>« Depuis que nous avons adopté la solution Premium, notre productivité a augmenté de 30%. L'investissement a été rentabilisé en 8 mois. »<br>— <em>Directeur technique, Entreprise ABC</em></p>
</blockquote>
<h3>Garanties exclusives</h3>
<ul>
    <li>Garantie 5 ans (au lieu de 3 pour la gamme standard)</li>
    <li>Support technique prioritaire 24/7</li>
    <li>Remplacement sous 48h en cas de panne</li>
    <li>Mises à jour firmware gratuites à vie</li>
</ul>""",
        order=2
    )
    db.add_all([lesson1_2_1, lesson1_2_2])
    db.flush()

    quiz1_2 = Quiz(
        module_id=mod1_2.id,
        title="Quiz — Gamme Premium",
        passing_score=70.0
    )
    db.add(quiz1_2)
    db.flush()

    q4 = Question(quiz_id=quiz1_2.id, text="Quel est le rendement supérieur de la gamme Premium ?", explanation="La gamme Premium offre un rendement supérieur de 40% par rapport à la gamme standard.", order=1)
    db.add(q4)
    db.flush()
    db.add_all([
        Answer(question_id=q4.id, text="20%", is_correct=False),
        Answer(question_id=q4.id, text="30%", is_correct=False),
        Answer(question_id=q4.id, text="40%", is_correct=True),
        Answer(question_id=q4.id, text="50%", is_correct=False),
    ])

    q5 = Question(quiz_id=quiz1_2.id, text="En combien de mois le client ABC a-t-il rentabilisé son investissement ?", explanation="Selon le témoignage, l'investissement a été rentabilisé en 8 mois.", order=2)
    db.add(q5)
    db.flush()
    db.add_all([
        Answer(question_id=q5.id, text="6 mois", is_correct=False),
        Answer(question_id=q5.id, text="8 mois", is_correct=True),
        Answer(question_id=q5.id, text="12 mois", is_correct=False),
        Answer(question_id=q5.id, text="18 mois", is_correct=False),
    ])

    q6 = Question(quiz_id=quiz1_2.id, text="Quelle est la durée de garantie de la gamme Premium ?", explanation="La gamme Premium bénéficie d'une garantie étendue de 5 ans.", order=3)
    db.add(q6)
    db.flush()
    db.add_all([
        Answer(question_id=q6.id, text="2 ans", is_correct=False),
        Answer(question_id=q6.id, text="3 ans", is_correct=False),
        Answer(question_id=q6.id, text="5 ans", is_correct=True),
        Answer(question_id=q6.id, text="10 ans", is_correct=False),
    ])

    # ── Course 2: Services ────────────────────────────────
    course2 = Course(
        title="Nos Services d'Accompagnement",
        description="Découvrez l'ensemble de nos services d'accompagnement client : installation, maintenance, formation et support technique.",
        category_id=cat_services.id,
        status=CourseStatus.PUBLISHED,
        duration_minutes=90,
        accent_color="#9b59b6",
        cover_image_url="https://images.unsplash.com/photo-1552664730-d307ca884978?auto=format&fit=crop&q=80&w=800"
    )
    db.add(course2)
    db.flush()

    mod2_1 = Module(
        course_id=course2.id,
        title="Services d'installation et mise en service",
        description="Processus d'installation et de mise en route chez le client.",
        order=1
    )
    db.add(mod2_1)
    db.flush()

    lesson2_1_1 = Lesson(
        module_id=mod2_1.id,
        title="Processus d'installation standard",
        content="""<h2>L'installation en 5 étapes</h2>
<p>Chaque installation suit un processus standardisé garantissant qualité et satisfaction client.</p>
<h3>Étape 1 : Audit préalable</h3>
<p>Un technicien certifié réalise un audit sur site pour évaluer les prérequis techniques et environnementaux.</p>
<h3>Étape 2 : Planification</h3>
<p>Élaboration d'un planning d'intervention détaillé en coordination avec le client.</p>
<h3>Étape 3 : Installation physique</h3>
<p>Mise en place du matériel selon les normes en vigueur (NF, CE, RoHS).</p>
<h3>Étape 4 : Configuration et tests</h3>
<p>Paramétrage complet et batterie de tests de conformité.</p>
<h3>Étape 5 : Formation utilisateur</h3>
<p>Session de prise en main avec les utilisateurs finaux et remise de la documentation.</p>""",
        order=1
    )
    db.add(lesson2_1_1)
    db.flush()

    quiz2_1 = Quiz(module_id=mod2_1.id, title="Quiz — Services d'installation", passing_score=70.0)
    db.add(quiz2_1)
    db.flush()

    q7 = Question(quiz_id=quiz2_1.id, text="Combien d'étapes comprend le processus d'installation standard ?", explanation="Le processus d'installation comprend 5 étapes clairement définies.", order=1)
    db.add(q7)
    db.flush()
    db.add_all([
        Answer(question_id=q7.id, text="3", is_correct=False),
        Answer(question_id=q7.id, text="4", is_correct=False),
        Answer(question_id=q7.id, text="5", is_correct=True),
        Answer(question_id=q7.id, text="6", is_correct=False),
    ])

    q8 = Question(quiz_id=quiz2_1.id, text="Quelle est la première étape du processus ?", explanation="La première étape est l'audit préalable réalisé par un technicien certifié.", order=2)
    db.add(q8)
    db.flush()
    db.add_all([
        Answer(question_id=q8.id, text="La planification", is_correct=False),
        Answer(question_id=q8.id, text="L'audit préalable", is_correct=True),
        Answer(question_id=q8.id, text="L'installation physique", is_correct=False),
        Answer(question_id=q8.id, text="La formation utilisateur", is_correct=False),
    ])

    q9 = Question(quiz_id=quiz2_1.id, text="Vrai ou Faux : La formation utilisateur est incluse dans le processus d'installation.", explanation="Vrai — L'étape 5 du processus prévoit une session de prise en main avec les utilisateurs.", question_type="true_false", order=3)
    db.add(q9)
    db.flush()
    db.add_all([
        Answer(question_id=q9.id, text="Vrai", is_correct=True),
        Answer(question_id=q9.id, text="Faux", is_correct=False),
    ])

    # ── Course 3: Internal Procedures ─────────────────────
    course3 = Course(
        title="Procédures Internes et Conformité",
        description="Maîtrisez les procédures internes de l'entreprise : qualité, sécurité, RGPD et processus RH.",
        category_id=cat_procedures.id,
        status=CourseStatus.PUBLISHED,
        duration_minutes=60
    )
    db.add(course3)
    db.flush()

    mod3_1 = Module(
        course_id=course3.id,
        title="Politique RGPD et protection des données",
        description="Comprendre et appliquer le RGPD au quotidien.",
        order=1
    )
    db.add(mod3_1)
    db.flush()

    lesson3_1_1 = Lesson(
        module_id=mod3_1.id,
        title="Les principes du RGPD",
        content="""<h2>Le RGPD en bref</h2>
<p>Le Règlement Général sur la Protection des Données (RGPD) est en vigueur depuis le <strong>25 mai 2018</strong>. Il s'applique à toutes les entreprises traitant des données personnelles de citoyens européens.</p>
<h3>Les 6 principes fondamentaux</h3>
<ol>
    <li><strong>Licéité</strong> — Tout traitement doit avoir une base légale</li>
    <li><strong>Limitation des finalités</strong> — Les données sont collectées pour un objectif précis</li>
    <li><strong>Minimisation</strong> — Ne collecter que les données strictement nécessaires</li>
    <li><strong>Exactitude</strong> — Maintenir les données à jour</li>
    <li><strong>Limitation de conservation</strong> — Ne pas conserver les données au-delà du nécessaire</li>
    <li><strong>Intégrité et confidentialité</strong> — Assurer la sécurité des données</li>
</ol>
<h3>Vos obligations au quotidien</h3>
<ul>
    <li>Ne jamais partager des données clients par email non sécurisé</li>
    <li>Verrouiller votre poste de travail en cas d'absence</li>
    <li>Signaler immédiatement toute suspicion de fuite de données</li>
    <li>Utiliser uniquement les outils approuvés par la DSI</li>
</ul>""",
        order=1
    )
    db.add(lesson3_1_1)
    db.flush()

    quiz3_1 = Quiz(module_id=mod3_1.id, title="Quiz — RGPD", passing_score=70.0)
    db.add(quiz3_1)
    db.flush()

    q10 = Question(quiz_id=quiz3_1.id, text="Depuis quand le RGPD est-il en vigueur ?", explanation="Le RGPD est entré en application le 25 mai 2018.", order=1)
    db.add(q10)
    db.flush()
    db.add_all([
        Answer(question_id=q10.id, text="1er janvier 2016", is_correct=False),
        Answer(question_id=q10.id, text="25 mai 2018", is_correct=True),
        Answer(question_id=q10.id, text="1er juin 2019", is_correct=False),
        Answer(question_id=q10.id, text="25 mai 2020", is_correct=False),
    ])

    q11 = Question(quiz_id=quiz3_1.id, text="Combien de principes fondamentaux le RGPD comporte-t-il ?", explanation="Le RGPD repose sur 6 principes fondamentaux.", order=2)
    db.add(q11)
    db.flush()
    db.add_all([
        Answer(question_id=q11.id, text="4", is_correct=False),
        Answer(question_id=q11.id, text="5", is_correct=False),
        Answer(question_id=q11.id, text="6", is_correct=True),
        Answer(question_id=q11.id, text="8", is_correct=False),
    ])

    q12 = Question(quiz_id=quiz3_1.id, text="Que devez-vous faire en cas de suspicion de fuite de données ?", explanation="Il faut signaler immédiatement toute suspicion de fuite à la DSI.", order=3)
    db.add(q12)
    db.flush()
    db.add_all([
        Answer(question_id=q12.id, text="Attendre la confirmation de la fuite", is_correct=False),
        Answer(question_id=q12.id, text="Signaler immédiatement", is_correct=True),
        Answer(question_id=q12.id, text="En parler à un collègue d'abord", is_correct=False),
        Answer(question_id=q12.id, text="Essayer de résoudre le problème soi-même", is_correct=False),
    ])

    # ── Course 4: Draft course ────────────────────────────
    course4 = Course(
        title="Nouvelles Solutions 2025 (en préparation)",
        description="Présentation des nouvelles solutions qui seront lancées au premier trimestre 2025.",
        category_id=cat_produits.id,
        status=CourseStatus.DRAFT,
        duration_minutes=45
    )
    db.add(course4)

    db.commit()
    print("   → 4 utilisateurs créés (1 admin + 3 apprenants)")
    print("   → 4 formations créées (3 publiées + 1 brouillon)")
    print("   → Identifiants admin : admin@entreprise.fr / admin123")
    print("   → Identifiants apprenant : jean@entreprise.fr / apprenant123")
