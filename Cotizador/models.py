import re
from unicodedata import normalize

from django.core.exceptions import ValidationError
from django.db import models

# Create your models here.


def validate_login_password(value):
    if len(value) < 8:
        raise ValidationError(
            'La contraseña debe tener al menos 8 caracteres.'
        )
    if not re.search(r'[A-Z]', value):
        raise ValidationError(
            'La contraseña debe contener al menos una mayúscula.'
        )
    if not re.search(r'\d', value):
        raise ValidationError(
            'La contraseña debe contener al menos un número.'
        )

def validate_login_username(value):
    if len(value) < 5:
        raise ValidationError(
            'El nombre de usuario debe tener al menos 5 caracteres.'
        )
    if not re.match(r'^[a-zA-Z0-9_]+$', value):
        raise ValidationError(
            'El nombre de usuario solo puede contener letras, números y guiones bajos.'
        )

def validate_login_email(value):
    if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', value):
        raise ValidationError(
            'El correo electrónico no tiene un formato válido.'
        )
        
def valida_nombre(value):
    nombre = normalize('NFC', value).replace(' ', '')
    if not nombre.isalpha():
        raise ValidationError('El nombre solo puede contener letras y espacios.')


def valida_empresa(value):
    empresa = normalize('NFC', value).replace(' ', '').replace('.', '')
    if not empresa.isalnum():
        raise ValidationError(
            'La empresa debe incluir al menos una letra o un número. '
            'También puede contener espacios y puntos.'
        )


class Login(models.Model):
    ROL_FIJO = 'Administrador CINTAC'
    
    #distinto del diagrama que hicimos en el informe.
    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=50, null=False, validators=[validate_login_username])
    password = models.CharField(
        max_length=50,
        null=False,
        validators=[validate_login_password],
    )
    email = models.CharField(max_length=100, null=False, validators=[validate_login_email])
    rol = models.CharField(
        max_length=50,
        default=ROL_FIJO,
        editable=False,
        null=False,
    )

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        self.rol = self.ROL_FIJO
        super().save(*args, **kwargs)

class ruta_logistica(models.Model):
    PUERTOS_ORIGEN = (
        ('Shanghai, China', 'Shanghai, China'),
        ('Ningbo, China', 'Ningbo, China'),
        ('Shenzhen, China', 'Shenzhen, China'),
        ('Qingdao, China', 'Qingdao, China'),
        ('Guangzhou, China', 'Guangzhou, China'),
        ('Tianjin, China', 'Tianjin, China'),
        ('Yokohama, Japon', 'Yokohama, Japon'),
        ('Tokyo, Japon', 'Tokyo, Japon'),
        ('Nagoya, Japon', 'Nagoya, Japon'),
        ('Kobe, Japon', 'Kobe, Japon'),
        ('Osaka, Japon', 'Osaka, Japon'),
        ('Barcelona, España', 'Barcelona, España'),
        ('Los Angeles, EE.UU', 'Los Angeles, EE.UU'),
        ('Callao, Perú', 'Callao, Perú'),
        ('San antonio, Chile', 'San antonio, Chile'),
        ('Valparaíso, Chile', 'Valparaíso, Chile')
    )
    
    PUERTOS_DESTINO = (
        ('Valparaíso, Chile', 'Valparaíso, Chile'),
        ('San Antonio, Chile', 'San Antonio, Chile'),
        ('Callao, Perú', 'Callao, Perú'),
    )

    id = models.AutoField(primary_key=True)
    puerto_origen = models.CharField(max_length=100, choices=PUERTOS_ORIGEN, null=False,)
    puerto_destino = models.CharField(max_length=100, null=False)
    dias_transito = models.IntegerField(null=False)

    @property
    def origen_visible(self):
        if self.puerto_origen.casefold() == 'san antonio, chile':
            return 'San Antonio, Chile'
        return self.puerto_origen

    @property
    def operacion(self):
        origen_chileno = self.origen_visible in {'San Antonio, Chile', 'Valparaíso, Chile'}
        destinos_importacion = {'San Antonio, Chile', 'Valparaíso, Chile', 'Valparaiso, Chile'}
        if self.puerto_destino in destinos_importacion:
            return None if origen_chileno else 'Importación'
        return 'Exportación' if origen_chileno else None

    def __str__(self):
        return f"{self.origen_visible} - {self.puerto_destino} ({self.dias_transito} días)"


class tarifa_contenedor(models.Model):
    id = models.AutoField(primary_key=True)
    id_ruta = models.ForeignKey(ruta_logistica, on_delete=models.CASCADE, null=False)
    #embarcador = models.CharField(max_length=100, choices=PROVEEDORES, null=False)
    tipo_contenedor = models.CharField(max_length=50, null=False)
    peso_max = models.IntegerField(null=False)
    costo_fijo = models.IntegerField(null=False)
    moneda_original = models.CharField(max_length=10, default='USD', null=False)

    def __str__(self):
        return f"{self.tipo_contenedor} - {self.id_ruta.puerto_origen} a {self.id_ruta.puerto_destino} ({self.costo_fijo} {self.moneda_original})"
    
class cotizacion_generada(models.Model):
    id = models.AutoField(primary_key=True)
    id_ruta = models.ForeignKey(ruta_logistica, on_delete=models.CASCADE, null=False)
    id_usuario = models.ForeignKey(Login, on_delete=models.CASCADE, null=False)
    fecha = models.DateTimeField(auto_now_add=True)
    nombre_cliente = models.CharField(max_length=100, validators=[valida_nombre], null=False)
    empresa = models.CharField(max_length=100, validators=[valida_empresa], null=False)
    correo_cliente = models.CharField(max_length=100, validators=[validate_login_email], null=False)
    descripcion_carga = models.TextField(null=False)
    peso_ingresado_kg = models.IntegerField(null=False)
    valor_carga_kg = models.IntegerField(null=True, blank=True)  # Valor histórico en CLP.
    valor_carga_usd = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    tipo_contenedor = models.CharField(max_length=50, null=False)
    cantidad_contenedores = models.IntegerField(null=False)
    flete_local = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gastos_portuarios = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    monto_IVA = models.DecimalField(max_digits=20, decimal_places=2)
    monto_total = models.DecimalField(max_digits=20, decimal_places=2)
    comprobante_pdf = models.BinaryField(null=True, blank=True, editable=False)
    dolar_manual = models.BooleanField(default=False)
    tasa_usd_clp = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    fecha_dolar = models.DateField(null=True, blank=True)


class DolarObservado(models.Model):
    fecha = models.DateField(primary_key=True)
    valor = models.DecimalField(max_digits=12, decimal_places=2)
