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
    """Fenêtre principale modernisée avec arrière-plan et notifications"""
    
    def __init__(self, root: ctk.CTk, db, file_handler):
        self.root = root
        self.db = db
        self.file_handler = file_handler
        self.current_folder_id = None
        self.folder_history = []
        self.is_admin_authenticated = False
        self.notification_count = 0
        
        if NOTIFICATIONS_AVAILABLE:
            self.notification_manager = NotificationManager(root)
        else:
            self.notification_manager = None
        
        # Configuration de la fenêtre
        self.root.title("Portail Document - SNTP")
        self.root.geometry("1400x900")
        self.root.resizable(True, True)
        
        # Centrer la fenêtre
        self.center_window()
        
        # Configuration de l'arrière-plan AVANT de créer les widgets
        self.bg_label = None
        self.setup_background()
        
        # Créer l'interface
        self.create_widgets()
        
        # Charger le contenu initial
        self.load_folder(None)
    
    def setup_background(self):
        """Configuration de l'arrière-plan avec background.png"""
        try:
            if os.path.exists("background.png"):
                from PIL import Image
                
                # Charger l'image de fond
                bg_image = Image.open("background.png")
                # Redimensionner à la taille de la fenêtre
                bg_image = bg_image.resize((1400, 900), Image.Resampling.LANCZOS)
                
                # Appliquer un overlay léger pour assombrir
                overlay = Image.new('RGBA', bg_image.size, (0, 0, 0, 40))
                bg_image = bg_image.convert("RGBA")
                bg_image = Image.alpha_composite(bg_image, overlay)
                
                # ✅ Utiliser CTkImage au lieu de PhotoImage
                self.bg_photo = ctk.CTkImage(
                    light_image=bg_image,
                    dark_image=bg_image,
                    size=(1400, 900)
                )
                
                # Label pour l'arrière-plan
                self.bg_label = ctk.CTkLabel(
                    self.root,
                    image=self.bg_photo,
                    text=""
                )
                self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
                self.bg_label.lower()
                
                print("✅ Background.png chargé avec CTkImage")
                
            else:
                print("⚠️ background.png non trouvé - utilisation du fond par défaut")
                self.root.configure(fg_color=("#1a1a2e", "#0f0f23"))
                
        except Exception as e:
            print(f"⚠️ Erreur chargement background.png: {e}")
            self.root.configure(fg_color=("#1a1a2e", "#0f0f23"))
    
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
        # ✅ Utiliser des couleurs hexadécimales normales (pas de rgba)
        navbar = ctk.CTkFrame(
            self.root,
            height=80,
            corner_radius=0,
            fg_color=("#1a1a1a", "#0d0d0d"),  # ✅ Couleurs hexadécimales simples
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
        
        # 🔔 BOUTON NOTIFICATIONS
        notification_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        notification_frame.pack(side="left", padx=5)
        
        self.notification_button = ctk.CTkButton(
            notification_frame,
            text="🔔",
            width=50,
            height=40,
            font=ctk.CTkFont(size=20),
            fg_color=("#6c757d", "#5a6268"),
            hover_color=("#7c858d", "#6a7278"),
            command=self.show_notifications
        )
        self.notification_button.pack()
        
        # Badge de notification (petit label rouge)
        self.notification_badge_frame = ctk.CTkFrame(
            notification_frame,
            width=22,
            height=22,
            corner_radius=11,
            fg_color="#dc3545"
        )
        self.notification_badge_frame.place(x=35, y=-5)
        
        self.notification_badge = ctk.CTkLabel(
            self.notification_badge_frame,
            text="0",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color="white",
            width=22,
            height=22
        )
        self.notification_badge.pack()
        
        # Masquer initialement
        self.notification_badge_frame.place_forget()
        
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
        # ✅ Couleur avec opacité simulée (couleurs plus claires)
        self.content_frame = ctk.CTkFrame(
            self.root,
            corner_radius=20,
            fg_color=("#e8e8e8", "#2a2a2a"),  # ✅ Couleurs normales plus claires
            border_width=1,
            border_color=("gray80", "gray30")
        )
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Bind pour redimensionnement du background
        self.root.bind('<Configure>', self.on_window_resize)
    
    def on_window_resize(self, event):
        """Ajuster le background lors du redimensionnement"""
        if event.widget == self.root and self.bg_label and os.path.exists("background.png"):
            try:
                from PIL import Image
                
                width = event.width
                height = event.height
                
                # Recharger et redimensionner l'image
                bg_image = Image.open("background.png")
                bg_image = bg_image.resize((width, height), Image.Resampling.LANCZOS)
                
                overlay = Image.new('RGBA', bg_image.size, (0, 0, 0, 40))
                bg_image = bg_image.convert("RGBA")
                bg_image = Image.alpha_composite(bg_image, overlay)
                
                # ✅ Mettre à jour CTkImage
                self.bg_photo = ctk.CTkImage(
                    light_image=bg_image,
                    dark_image=bg_image,
                    size=(width, height)
                )
                self.bg_label.configure(image=self.bg_photo)
                self.bg_label.lower()
                
            except Exception as e:
                print(f"⚠️ Erreur redimensionnement background: {e}")
    
    def create_navbar_logo(self, parent):
        """Créer le logo dans la navbar"""
        try:
            if os.path.exists("sntp.png"):
                from PIL import Image
                
                logo_image = Image.open("sntp.png")
                logo_image = logo_image.resize((50, 50), Image.Resampling.LANCZOS)
                
                # ✅ Utiliser CTkImage
                self.navbar_logo = ctk.CTkImage(
                    light_image=logo_image,
                    dark_image=logo_image,
                    size=(50, 50)
                )
                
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
    
    def show_notifications(self):
        """Afficher le panneau de notifications"""
        notif_window = ctk.CTkToplevel(self.root)
        notif_window.title("🔔 Notifications")
        notif_window.geometry("400x500")
        notif_window.transient(self.root)
        
        # Centrer la fenêtre
        notif_window.update_idletasks()
        x = (notif_window.winfo_screenwidth() // 2) - 200
        y = (notif_window.winfo_screenheight() // 2) - 250
        notif_window.geometry(f'400x500+{x}+{y}')
        
        # En-tête
        header = ctk.CTkFrame(
            notif_window,
            height=60,
            fg_color=("#1f538d", "#14375e"),
            corner_radius=0
        )
        header.pack(fill="x")
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header,
            text="🔔 Centre de Notifications",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white"
        ).pack(pady=15)
        
        # Zone de contenu scrollable
        scroll_frame = ctk.CTkScrollableFrame(
            notif_window,
            fg_color=("gray90", "gray20")
        )
        scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Afficher les notifications
        if self.notification_count == 0:
            ctk.CTkLabel(
                scroll_frame,
                text="📭 Aucune notification",
                font=ctk.CTkFont(size=16),
                text_color=("gray50", "gray60")
            ).pack(expand=True, pady=100)
        else:
            for i in range(self.notification_count):
                self.create_notification_item(scroll_frame, f"Notification {i+1}")
        
        # Bouton fermer
        ctk.CTkButton(
            notif_window,
            text="✖️ Fermer",
            height=40,
            fg_color=("#dc3545", "#b02a37"),
            hover_color=("#e04555", "#c03545"),
            command=notif_window.destroy
        ).pack(pady=10)
        
        # Réinitialiser le compteur
        self.notification_count = 0
        self.update_notification_badge()
    
    def create_notification_item(self, parent, text: str):
        """Créer un élément de notification"""
        item = ctk.CTkFrame(
            parent,
            height=80,
            fg_color=("white", "gray30"),
            corner_radius=10,
            border_width=1,
            border_color=("gray70", "gray50")
        )
        item.pack(fill="x", pady=5)
        item.pack_propagate(False)
        
        ctk.CTkLabel(
            item,
            text="🔔",
            font=ctk.CTkFont(size=24)
        ).pack(side="left", padx=15)
        
        ctk.CTkLabel(
            item,
            text=text,
            font=ctk.CTkFont(size=14),
            anchor="w"
        ).pack(side="left", fill="x", expand=True, padx=10)
    
    def update_notification_badge(self):
        """Mettre à jour le badge de notifications"""
        if self.notification_count > 0:
            self.notification_badge.configure(text=str(self.notification_count))
            self.notification_badge_frame.place(x=35, y=-5)  # Afficher
        else:
            self.notification_badge_frame.place_forget()  # Masquer
    
    def add_notification(self, message: str):
        """Ajouter une notification"""
        self.notification_count += 1
        self.update_notification_badge()
        
        if self.notification_manager:
            self.notification_manager.show_app_notification("Notification", message)
    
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
        
        self.add_notification("Connexion administrateur réussie")
        self.open_admin()
    
    def show_admin_menu(self):
        """Afficher le menu admin"""
        menu_window = ctk.CTkToplevel(self.root)
        menu_window.title("Menu Admin")
        menu_window.geometry("300x250")
        menu_window.transient(self.root)
        menu_window.grab_set()
        
        menu_window.update_idletasks()
        x = (menu_window.winfo_screenwidth() // 2) - 150
        y = (menu_window.winfo_screenheight() // 2) - 125
        menu_window.geometry(f'300x250+{x}+{y}')
        
        ctk.CTkLabel(
            menu_window,
            text="⚙️ Menu Administrateur",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=20)
        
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
            self.add_notification("Déconnexion administrateur")
    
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
        
        if self.folder_history:
            self.back_button.configure(state="normal")
        else:
            self.back_button.configure(state="disabled")
        
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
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
        
        self.add_notification("Contenu rafraîchi")
        
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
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
