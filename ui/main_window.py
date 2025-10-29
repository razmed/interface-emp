import customtkinter as ctk
from tkinter import messagebox
from typing import Optional
from .folder_view import FolderView
from .search_window import SearchWindow
from .login_window import LoginWindow
try:
    from utils.notifications import NotificationManager
    NOTIFICATIONS_AVAILABLE = True
except ImportError:
    NOTIFICATIONS_AVAILABLE = False
    print("⚠️ Module notifications non disponible")
import os

class MainWindow:
    """Fenêtre principale modernisée avec arrière-plan et recherche"""
    
    def __init__(self, root: ctk.CTk, db, file_handler):
        self.root = root
        self.db = db
        self.file_handler = file_handler
        self.current_folder_id = None
        self.folder_history = []
        self.is_admin_authenticated = False
        
        if NOTIFICATIONS_AVAILABLE:
            self.notification_manager = NotificationManager(root)
        else:
            self.notification_manager = None
        
        # Configuration de la fenêtre
        self.root.title("Portail Document - SNTP")
        self.root.geometry("1400x900")
        
        # Configuration de l'arrière-plan
        self.setup_background()
        
        # Centrer la fenêtre
        self.center_window()
        
        # Créer l'interface
        self.create_widgets()
        
        # Charger le contenu initial
        self.load_folder(None)
    
    def setup_background(self):
        """Configuration de l'arrière-plan avec background.png"""
        try:
            if os.path.exists("background.png"):
                from PIL import Image, ImageTk
                
                # Charger l'image de fond
                bg_image = Image.open("background.png")
                # Redimensionner à la taille de la fenêtre
                bg_image = bg_image.resize((1400, 900), Image.Resampling.LANCZOS)
                
                # Appliquer un overlay semi-transparent
                overlay = Image.new('RGBA', bg_image.size, (0, 0, 0, 50))
                bg_image = bg_image.convert("RGBA")
                bg_image = Image.alpha_composite(bg_image, overlay)
                
                self.bg_photo = ImageTk.PhotoImage(bg_image)
                
                # Label pour l'arrière-plan
                bg_label = ctk.CTkLabel(
                    self.root,
                    image=self.bg_photo,
                    text=""
                )
                bg_label.place(x=0, y=0, relwidth=1, relheight=1)
                
        except Exception as e:
            print(f"⚠️ Erreur chargement background.png: {e}")
    
    def center_window(self):
        """Centrer la fenêtre sur l'écran"""
        self.root.update_idletasks()
        width = 1400
        height = 900
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """Créer les widgets de l'interface moderne"""
        # ============= NAVBAR SUPÉRIEURE =============
        navbar = ctk.CTkFrame(
            self.root,
            height=80,
            corner_radius=0,
            fg_color=("#1a1a1a", "#0d0d0d"),
            border_width=0
        )
        navbar.pack(fill="x", side="top")
        navbar.pack_propagate(False)
        
        # Frame gauche pour logo et titre
        left_frame = ctk.CTkFrame(navbar, fg_color="transparent")
        left_frame.pack(side="left", padx=30, pady=15)
        
        # Logo SNTP si disponible
        self.create_navbar_logo(left_frame)
        
        # Titre et sous-titre
        title_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        title_frame.pack(side="left")
        
        title_label = ctk.CTkLabel(
            title_frame,
            text="Portail Document",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=("#ffffff", "#ffffff")
        )
        title_label.pack(anchor="w")
        
        subtitle_label = ctk.CTkLabel(
            title_frame,
            text="Société Nationale des Travaux Publics",
            font=ctk.CTkFont(size=12),
            text_color=("#a0a0a0", "#808080")
        )
        subtitle_label.pack(anchor="w")
        
        # Frame droite pour boutons de navigation
        right_frame = ctk.CTkFrame(navbar, fg_color="transparent")
        right_frame.pack(side="right", padx=30, pady=15)
        
        # Bouton Recherche
        search_button = ctk.CTkButton(
            right_frame,
            text="🔍 Rechercher",
            width=130,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("#28a745", "#1e7e34"),
            hover_color=("#32b349", "#229143"),
            command=self.open_search
        )
        search_button.pack(side="left", padx=5)
        
        # Bouton Retour
        self.back_button = ctk.CTkButton(
            right_frame,
            text="⬅️ Retour",
            width=120,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("#4a4a4a", "#2a2a2a"),
            hover_color=("#5a5a5a", "#3a3a3a"),
            command=self.go_back,
            state="disabled"
        )
        self.back_button.pack(side="left", padx=5)
        
        # Bouton Accueil
        home_button = ctk.CTkButton(
            right_frame,
            text="🏠 Accueil",
            width=120,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("#1f538d", "#14375e"),
            hover_color=("#2563a8", "#1a4a7a"),
            command=lambda: self.load_folder(None, clear_history=True)
        )
        home_button.pack(side="left", padx=5)
        
        # Bouton Admin
        self.admin_button = ctk.CTkButton(
            right_frame,
            text="⚙️ Admin",
            width=120,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=("#dc3545", "#b02a37"),
            hover_color=("#e04555", "#c03545"),
            command=self.toggle_admin
        )
        self.admin_button.pack(side="left", padx=5)
        
        # ============= ZONE DE CONTENU =============
        self.content_frame = ctk.CTkFrame(
            self.root,
            corner_radius=20,
            fg_color=("gray90", "gray13"),
            border_width=1,
            border_color=("gray80", "gray30")
        )
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=20)
    
    def create_navbar_logo(self, parent):
        """Créer le logo dans la navbar"""
        try:
            if os.path.exists("sntp.png"):
                from PIL import Image, ImageTk
                
                logo_image = Image.open("sntp.png")
                logo_image = logo_image.resize((50, 50), Image.Resampling.LANCZOS)
                self.navbar_logo = ImageTk.PhotoImage(logo_image)
                
                logo_label = ctk.CTkLabel(
                    parent,
                    image=self.navbar_logo,
                    text=""
                )
                logo_label.pack(side="left", padx=(0, 15))
                return
                
        except Exception as e:
            print(f"⚠️ Erreur logo navbar: {e}")
        
        # Logo emoji de fallback
        logo_label = ctk.CTkLabel(
            parent,
            text="📁",
            font=ctk.CTkFont(size=32, weight="bold")
        )
        logo_label.pack(side="left", padx=(0, 15))
    
    def open_search(self):
        """Ouvrir la fenêtre de recherche"""
        try:
            search_window = ctk.CTkToplevel(self.root)
            SearchWindow(search_window, self.db, self.file_handler, self.navigate_to_folder)
        except Exception as e:
            messagebox.showerror("Erreur", f"❌ Impossible d'ouvrir la recherche:\n{e}")
    
    def navigate_to_folder(self, folder_id: int):
        """Naviguer vers un dossier spécifique"""
        self.load_folder(folder_id)
    
    def toggle_admin(self):
        """Basculer entre connexion et déconnexion admin"""
        if self.is_admin_authenticated:
            self.show_admin_menu()
        else:
            self.open_admin_login()
    
    def open_admin_login(self):
        """Ouvrir la fenêtre de connexion admin"""
        try:
            LoginWindow(self.root, self.db, self.on_admin_success)
        except Exception as e:
            messagebox.showerror("Erreur", f"❌ Impossible d'ouvrir la connexion admin:\n{e}")
    
    def on_admin_success(self):
        """Callback de succès de connexion admin"""
        self.is_admin_authenticated = True
        self.admin_button.configure(
            text="⚙️ Admin ✓",
            fg_color=("#28a745", "#1e7e34")
        )
        
        # Notification de succès
        if self.notification_manager:
            self.notification_manager.show_system_notification(
                "🔐 Connexion Admin",
                "Vous êtes maintenant connecté en tant qu'administrateur"
            )
        
        # Ouvrir directement le panel admin
        self.open_admin()
    
    def show_admin_menu(self):
        """Afficher le menu admin"""
        menu_window = ctk.CTkToplevel(self.root)
        menu_window.title("Menu Admin")
        menu_window.geometry("300x250")
        menu_window.transient(self.root)
        menu_window.grab_set()
        
        # Centrer
        menu_window.update_idletasks()
        x = (menu_window.winfo_screenwidth() // 2) - 150
        y = (menu_window.winfo_screenheight() // 2) - 125
        menu_window.geometry(f'300x250+{x}+{y}')
        
        # Titre
        ctk.CTkLabel(
            menu_window,
            text="⚙️ Menu Administrateur",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=20)
        
        # Bouton Panel Admin
        ctk.CTkButton(
            menu_window,
            text="📊 Ouvrir Panel Admin",
            width=220,
            height=45,
            font=ctk.CTkFont(size=14),
            fg_color=("#1f538d", "#14375e"),
            hover_color=("#2563a8", "#1a4a7a"),
            command=lambda: [menu_window.destroy(), self.open_admin()]
        ).pack(pady=10)
        
        # Bouton Recherche Admin
        ctk.CTkButton(
            menu_window,
            text="🔍 Recherche Avancée",
            width=220,
            height=45,
            font=ctk.CTkFont(size=14),
            fg_color=("#28a745", "#1e7e34"),
            hover_color=("#32b349", "#229143"),
            command=lambda: [menu_window.destroy(), self.open_search()]
        ).pack(pady=10)
        
        # Bouton Déconnexion
        ctk.CTkButton(
            menu_window,
            text="🚪 Se Déconnecter",
            width=220,
            height=45,
            font=ctk.CTkFont(size=14),
            fg_color=("#dc3545", "#b02a37"),
            hover_color=("#e04555", "#c03545"),
            command=lambda: [menu_window.destroy(), self.logout_admin()]
        ).pack(pady=10)
    
    def logout_admin(self):
        """Déconnecter l'administrateur"""
        response = messagebox.askyesno(
            "Déconnexion",
            "Voulez-vous vous déconnecter du mode administrateur ?",
            icon='question'
        )
        
        if response:
            self.is_admin_authenticated = False
            self.admin_button.configure(
                text="⚙️ Admin",
                fg_color=("#dc3545", "#b02a37")
            )
            
            # Notification de déconnexion
            if self.notification_manager:
                self.notification_manager.show_system_notification(
                    "🚪 Déconnexion",
                    "Vous avez été déconnecté du mode administrateur"
                )
    
    def open_admin(self):
        """Ouvrir le panneau d'administration"""
        try:
            from .admin_window import AdminWindow
            admin_window = ctk.CTkToplevel(self.root)
            AdminWindow(admin_window, self.db, self.file_handler, self.refresh_content)
        except Exception as e:
            messagebox.showerror("Erreur", f"❌ Impossible d'ouvrir le panel admin:\n{e}")
    
    def load_folder(self, folder_id: Optional[int], clear_history: bool = False):
        """Charger le contenu d'un dossier"""
        print(f"🔍 MAIN: Chargement du dossier ID={folder_id}")
        
        if clear_history:
            self.folder_history = []
        elif self.current_folder_id is not None:
            self.folder_history.append(self.current_folder_id)
        
        self.current_folder_id = folder_id
        
        # Activer/désactiver le bouton retour
        if self.folder_history:
            self.back_button.configure(state="normal")
        else:
            self.back_button.configure(state="disabled")
        
        # Nettoyer le contenu précédent
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        # Créer le FolderView
        try:
            folder_view = FolderView(
                self.content_frame,
                self.db,
                self.file_handler,
                folder_id,
                on_folder_open=self.handle_folder_open,
                notification_manager=self.notification_manager
            )
            folder_view.pack(fill="both", expand=True, padx=20, pady=20)
        except Exception as e:
            print(f"❌ Erreur lors du chargement du dossier: {e}")
            # Fallback simple
            error_label = ctk.CTkLabel(
                self.content_frame,
                text=f"❌ Erreur lors du chargement:\n{e}",
                font=ctk.CTkFont(size=16)
            )
            error_label.pack(expand=True)
    
    def handle_folder_open(self, folder_id: int):
        """Gérer l'ouverture d'un dossier"""
        print(f"✅ MAIN: Callback reçu pour ouvrir le dossier ID={folder_id}")
        self.load_folder(folder_id)
    
    def go_back(self):
        """Retourner au dossier précédent"""
        if self.folder_history:
            previous_folder_id = self.folder_history.pop()
            
            print(f"⬅️ MAIN: Retour au dossier ID={previous_folder_id}")
            
            self.current_folder_id = previous_folder_id
            
            if self.folder_history:
                self.back_button.configure(state="normal")
            else:
                self.back_button.configure(state="disabled")
            
            # Nettoyer et recharger
            for widget in self.content_frame.winfo_children():
                widget.destroy()
            
            try:
                folder_view = FolderView(
                    self.content_frame,
                    self.db,
                    self.file_handler,
                    previous_folder_id,
                    on_folder_open=self.handle_folder_open,
                    notification_manager=self.notification_manager
                )
                folder_view.pack(fill="both", expand=True, padx=20, pady=20)
            except Exception as e:
                print(f"❌ Erreur lors du retour: {e}")
    
    def refresh_content(self):
        """Rafraîchir le contenu affiché"""
        print(f"🔄 MAIN: Rafraîchissement du dossier ID={self.current_folder_id}")
        
        # Nettoyer
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        # Recharger
        try:
            folder_view = FolderView(
                self.content_frame,
                self.db,
                self.file_handler,
                self.current_folder_id,
                on_folder_open=self.handle_folder_open,
                notification_manager=self.notification_manager
            )
            folder_view.pack(fill="both", expand=True, padx=20, pady=20)
        except Exception as e:
            print(f"❌ Erreur lors du rafraîchissement: {e}")
