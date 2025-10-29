import sqlite3
import os
import hashlib
from datetime import datetime
from typing import Optional, List, Dict, Any
import bcrypt
try:
    from cryptography.fernet import Fernet
    CRYPTO_AVAILABLE = True
except ImportError:
    print("⚠️ cryptography non installé - chiffrement désactivé")
    CRYPTO_AVAILABLE = False

class Database:
    """Gestion de la base de données SQLite avec sécurité renforcée et migration automatique"""
    
    def __init__(self, db_path: str = "portal.db"):
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        
        if CRYPTO_AVAILABLE:
            self.encryption_key = self._get_or_create_encryption_key()
            self.fernet = Fernet(self.encryption_key)
        else:
            self.encryption_key = None
            self.fernet = None
            
        self.connect()
        self.migrate_database()  # Migration automatique
        self.create_tables()
        self.create_default_admin()
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Générer ou récupérer la clé de chiffrement"""
        if not CRYPTO_AVAILABLE:
            return b''
            
        key_file = "encryption.key"
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            print("🔑 Clé de chiffrement générée")
            return key
    
    def encrypt_sensitive_data(self, data: str) -> str:
        """Chiffrer des données sensibles"""
        if not CRYPTO_AVAILABLE or not self.fernet:
            return data
        return self.fernet.encrypt(data.encode()).decode()
    
    def decrypt_sensitive_data(self, encrypted_data: str) -> str:
        """Déchiffrer des données sensibles"""
        if not CRYPTO_AVAILABLE or not self.fernet:
            return encrypted_data
        try:
            return self.fernet.decrypt(encrypted_data.encode()).decode()
        except:
            return encrypted_data
    
    def connect(self):
        """Établir la connexion à la base de données"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
            self.cursor = self.conn.cursor()
            print(f"✅ Connexion à la base de données réussie: {self.db_path}")
        except sqlite3.Error as e:
            print(f"❌ Erreur de connexion à la base de données: {e}")
            raise
    
    def migrate_database(self):
        """Migration automatique de la base de données"""
        try:
            # Vérifier si la table files existe
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='files'")
            if not self.cursor.fetchone():
                print("Nouvelle base de données - pas de migration nécessaire")
                return
            
            # Vérifier les colonnes de la table files
            self.cursor.execute("PRAGMA table_info(files)")
            columns = [column[1] for column in self.cursor.fetchall()]
            
            # Ajouter file_size si elle n'existe pas
            if 'file_size' not in columns:
                print("🔄 Ajout de la colonne file_size...")
                self.cursor.execute("ALTER TABLE files ADD COLUMN file_size INTEGER DEFAULT 0")
                
                # Calculer les tailles des fichiers existants
                self.cursor.execute("SELECT id, filepath FROM files")
                files = self.cursor.fetchall()
                
                for file_id, filepath in files:
                    try:
                        if os.path.exists(filepath):
                            size = os.path.getsize(filepath)
                            self.cursor.execute("UPDATE files SET file_size = ? WHERE id = ?", (size, file_id))
                    except Exception as e:
                        print(f"⚠️ Erreur calcul taille pour {filepath}: {e}")
            
            # Ajouter file_hash si elle n'existe pas
            if 'file_hash' not in columns:
                print("🔄 Ajout de la colonne file_hash...")
                self.cursor.execute("ALTER TABLE files ADD COLUMN file_hash TEXT DEFAULT ''")
            
            # Vérifier la table admins pour bcrypt
            self.cursor.execute("PRAGMA table_info(admins)")
            admin_columns = [column[1] for column in self.cursor.fetchall()]
            
            if 'password' in admin_columns and 'password_hash' not in admin_columns:
                print("🔄 Migration des mots de passe vers bcrypt...")
                self.cursor.execute("ALTER TABLE admins ADD COLUMN password_hash TEXT")
                
                # Migrer les mots de passe existants
                self.cursor.execute("SELECT id, password FROM admins WHERE password_hash IS NULL OR password_hash = ''")
                admins = self.cursor.fetchall()
                
                for admin_id, old_password in admins:
                    if old_password:
                        password_hash = bcrypt.hashpw(old_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                        self.cursor.execute("UPDATE admins SET password_hash = ? WHERE id = ?", (password_hash, admin_id))
            
            self.conn.commit()
            print("✅ Migration automatique terminée")
            
        except Exception as e:
            print(f"⚠️ Erreur lors de la migration: {e}")
            self.conn.rollback()
    
    def create_tables(self):
        """Créer les tables nécessaires avec métadonnées pour la recherche"""
        try:
            # Table admins avec hash bcrypt
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS admins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    password TEXT,
                    password_hash TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Table folders
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    parent_id INTEGER DEFAULT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_id) REFERENCES folders(id) ON DELETE CASCADE
                )
            """)
            
            # Table files avec métadonnées pour recherche
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    folder_id INTEGER NOT NULL,
                    filename TEXT NOT NULL,
                    filepath TEXT NOT NULL,
                    file_size INTEGER DEFAULT 0,
                    file_hash TEXT DEFAULT '',
                    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (folder_id) REFERENCES folders(id) ON DELETE CASCADE
                )
            """)
            
            # Index pour optimiser la recherche
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_filename ON files(filename)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_uploaded_at ON files(uploaded_at)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_size ON files(file_size)")
            
            self.conn.commit()
            print("✅ Tables créées avec succès")
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la création des tables: {e}")
            raise
    
    def create_default_admin(self):
        """Créer un compte admin par défaut avec bcrypt"""
        try:
            self.cursor.execute("SELECT COUNT(*) FROM admins WHERE email = ?", ('admin',))
            if self.cursor.fetchone()[0] == 0:
                # Hasher le mot de passe avec bcrypt
                password_hash = bcrypt.hashpw('admin'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                self.cursor.execute(
                    "INSERT INTO admins (email, password, password_hash) VALUES (?, ?, ?)",
                    ('admin', 'admin', password_hash)
                )
                self.conn.commit()
                print("✅ Admin par défaut créé avec hash bcrypt (admin/admin)")
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la création de l'admin: {e}")
    
    def authenticate_admin(self, email: str, password: str) -> bool:
        """Authentifier un administrateur avec bcrypt"""
        try:
            self.cursor.execute(
                "SELECT password, password_hash FROM admins WHERE email = ?",
                (email,)
            )
            result = self.cursor.fetchone()
            if result:
                # Essayer d'abord avec bcrypt
                if result['password_hash']:
                    return bcrypt.checkpw(password.encode('utf-8'), result['password_hash'].encode('utf-8'))
                # Fallback pour les anciens mots de passe
                elif result['password']:
                    return result['password'] == password
            return False
        except sqlite3.Error as e:
            print(f"❌ Erreur d'authentification: {e}")
            return False
    
    # ==================== GESTION DES DOSSIERS ====================
    
    def create_folder(self, name: str, parent_id: Optional[int] = None) -> int:
        """Créer un nouveau dossier"""
        try:
            self.cursor.execute(
                "INSERT INTO folders (name, parent_id) VALUES (?, ?)",
                (name, parent_id)
            )
            self.conn.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la création du dossier: {e}")
            raise
    
    def get_folder(self, folder_id: int) -> Optional[Dict[str, Any]]:
        """Récupérer un dossier par son ID"""
        try:
            self.cursor.execute("SELECT * FROM folders WHERE id = ?", (folder_id,))
            row = self.cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la récupération du dossier: {e}")
            return None
    
    def get_all_folders(self) -> List[Dict[str, Any]]:
        """Récupérer tous les dossiers"""
        try:
            self.cursor.execute("SELECT * FROM folders ORDER BY name ASC")
            return [dict(row) for row in self.cursor.fetchall()]
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la récupération des dossiers: {e}")
            return []
    
    def get_subfolders(self, parent_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Récupérer les sous-dossiers d'un dossier parent"""
        try:
            if parent_id is None:
                self.cursor.execute(
                    "SELECT * FROM folders WHERE parent_id IS NULL ORDER BY name ASC"
                )
            else:
                self.cursor.execute(
                    "SELECT * FROM folders WHERE parent_id = ? ORDER BY name ASC",
                    (parent_id,)
                )
            return [dict(row) for row in self.cursor.fetchall()]
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la récupération des sous-dossiers: {e}")
            return []
    
    def update_folder(self, folder_id: int, name: str) -> bool:
        """Renommer un dossier"""
        try:
            self.cursor.execute(
                "UPDATE folders SET name = ? WHERE id = ?",
                (name, folder_id)
            )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la mise à jour du dossier: {e}")
            return False
    
    def delete_folder(self, folder_id: int) -> bool:
        """Supprimer un dossier et ses fichiers"""
        try:
            # Supprimer les fichiers du dossier
            self.cursor.execute("SELECT filepath FROM files WHERE folder_id = ?", (folder_id,))
            files = self.cursor.fetchall()
            
            # Supprimer les fichiers physiques
            for file in files:
                try:
                    if os.path.exists(file['filepath']):
                        os.remove(file['filepath'])
                except Exception as e:
                    print(f"⚠️ Impossible de supprimer le fichier {file['filepath']}: {e}")
            
            # Supprimer le dossier de la base
            self.cursor.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la suppression du dossier: {e}")
            return False
    
    def get_folder_path(self, folder_id: int) -> List[Dict[str, Any]]:
        """Récupérer le chemin complet d'un dossier (breadcrumb)"""
        path = []
        current_id = folder_id
        
        while current_id is not None:
            folder = self.get_folder(current_id)
            if folder:
                path.insert(0, folder)
                current_id = folder['parent_id']
            else:
                break
        
        return path
    
    # ==================== GESTION DES FICHIERS AVEC MÉTADONNÉES ====================
    
    def add_file(self, folder_id: int, filename: str, filepath: str) -> int:
        """Ajouter un fichier à la base de données avec métadonnées"""
        try:
            # Calculer la taille et le hash
            file_size = os.path.getsize(filepath) if os.path.exists(filepath) else 0
            file_hash = self._calculate_file_hash(filepath)
            
            self.cursor.execute(
                "INSERT INTO files (folder_id, filename, filepath, file_size, file_hash) VALUES (?, ?, ?, ?, ?)",
                (folder_id, filename, filepath, file_size, file_hash)
            )
            self.conn.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de l'ajout du fichier: {e}")
            raise
    
    def _calculate_file_hash(self, filepath: str) -> str:
        """Calculer le hash SHA256 d'un fichier"""
        try:
            hash_sha256 = hashlib.sha256()
            with open(filepath, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            print(f"⚠️ Erreur calcul hash: {e}")
            return ""
    
    def get_files_in_folder(self, folder_id: int) -> List[Dict[str, Any]]:
        """Récupérer tous les fichiers d'un dossier"""
        try:
            self.cursor.execute(
                "SELECT * FROM files WHERE folder_id = ? ORDER BY uploaded_at DESC",
                (folder_id,)
            )
            return [dict(row) for row in self.cursor.fetchall()]
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la récupération des fichiers: {e}")
            return []
    
    def get_file(self, file_id: int) -> Optional[Dict[str, Any]]:
        """Récupérer un fichier par son ID"""
        try:
            self.cursor.execute("SELECT * FROM files WHERE id = ?", (file_id,))
            row = self.cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la récupération du fichier: {e}")
            return None
    
    def delete_file(self, file_id: int) -> bool:
        """Supprimer un fichier"""
        try:
            # Récupérer le chemin du fichier
            file = self.get_file(file_id)
            if file:
                # Supprimer le fichier physique
                try:
                    if os.path.exists(file['filepath']):
                        os.remove(file['filepath'])
                except Exception as e:
                    print(f"⚠️ Impossible de supprimer le fichier physique: {e}")
                
                # Supprimer de la base
                self.cursor.execute("DELETE FROM files WHERE id = ?", (file_id,))
                self.conn.commit()
                return True
            return False
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la suppression du fichier: {e}")
            return False
    
    # ==================== RECHERCHE AVANCÉE ====================
    
    def search_files(self, 
                    filename: str = "", 
                    extension: str = "",
                    date_from: Optional[datetime] = None,
                    date_to: Optional[datetime] = None,
                    folder_id: Optional[int] = None,
                    min_size: Optional[int] = None,
                    max_size: Optional[int] = None) -> List[Dict[str, Any]]:
        """Recherche avancée de fichiers"""
        try:
            conditions = []
            params = []
            
            # Recherche par nom (partielle, insensible à la casse)
            if filename:
                conditions.append("LOWER(filename) LIKE ?")
                params.append(f"%{filename.lower()}%")
            
            # Filtre par extension
            if extension:
                conditions.append("LOWER(filename) LIKE ?")
                params.append(f"%.{extension.lower()}")
            
            # Filtre par date
            if date_from:
                conditions.append("uploaded_at >= ?")
                params.append(date_from.isoformat())
            
            if date_to:
                conditions.append("uploaded_at <= ?")
                params.append(date_to.isoformat())
            
            # Filtre par dossier (récursif)
            if folder_id is not None:
                folder_ids = self._get_all_subfolder_ids(folder_id)
                folder_ids.append(folder_id)
                placeholders = ','.join(['?'] * len(folder_ids))
                conditions.append(f"folder_id IN ({placeholders})")
                params.extend(folder_ids)
            
            # Filtre par taille (si les colonnes existent)
            try:
                self.cursor.execute("PRAGMA table_info(files)")
                columns = [column[1] for column in self.cursor.fetchall()]
                
                if 'file_size' in columns:
                    if min_size is not None:
                        conditions.append("file_size >= ?")
                        params.append(min_size)
                    
                    if max_size is not None:
                        conditions.append("file_size <= ?")
                        params.append(max_size)
            except:
                pass  # Ignorer si problème avec les colonnes
            
            # Construction de la requête
            query = "SELECT * FROM files"
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            query += " ORDER BY uploaded_at DESC"
            
            self.cursor.execute(query, params)
            return [dict(row) for row in self.cursor.fetchall()]
            
        except sqlite3.Error as e:
            print(f"❌ Erreur lors de la recherche: {e}")
            return []
    
    def _get_all_subfolder_ids(self, folder_id: int) -> List[int]:
        """Récupérer récursivement tous les IDs des sous-dossiers"""
        subfolder_ids = []
        subfolders = self.get_subfolders(folder_id)
        
        for subfolder in subfolders:
            subfolder_ids.append(subfolder['id'])
            subfolder_ids.extend(self._get_all_subfolder_ids(subfolder['id']))
        
        return subfolder_ids
    
    def count_files_in_folder(self, folder_id: int, recursive: bool = False) -> int:
        """Compter les fichiers dans un dossier"""
        try:
            if not recursive:
                self.cursor.execute(
                    "SELECT COUNT(*) as count FROM files WHERE folder_id = ?",
                    (folder_id,)
                )
                return self.cursor.fetchone()[0]
            else:
                # Compter récursivement
                count = self.count_files_in_folder(folder_id, recursive=False)
                subfolders = self.get_subfolders(folder_id)
                for subfolder in subfolders:
                    count += self.count_files_in_folder(subfolder['id'], recursive=True)
                return count
        except sqlite3.Error as e:
            print(f"❌ Erreur lors du comptage des fichiers: {e}")
            return 0
    
    def close(self):
        """Fermer la connexion à la base de données"""
        if self.conn:
            self.conn.close()
            print("✅ Connexion à la base de données fermée")
