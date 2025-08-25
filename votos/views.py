from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.utils import timezone
from django.db.models import Avg, Count
from .models import Participant, Vote, Result, Submission

def _get_me(request):
    pid = request.session.get("participant_id")
    if not pid:
        return None
    try:
        return Participant.objects.get(id=pid)
    except Participant.DoesNotExist:
        return None

def home(request):
    me = _get_me(request)
    return render(request, "votos/home.html", {"me": me})

def login_view(request):
    if request.method == "POST":
        code = request.POST.get("code", "").strip()
        try:
            p = Participant.objects.get(code=code)
            request.session["participant_id"] = p.id
            messages.success(request, f"Hola, {p.name} 👋")
            return redirect("hoy")
        except Participant.DoesNotExist:
            messages.error(request, "Código incorrecto.")
    return render(request, "votos/login.html")

def logout_view(request):
    request.session.flush()
    return redirect("home")

def hoy(request):
    me = _get_me(request)
    if not me:
        return redirect("login")

    if me.is_admin:
        messages.info(request, "Eres el administrador. Gestiona desde el panel.")
        return redirect("admin_panel")

    today = timezone.localdate()
    envio_hecho = Submission.objects.filter(day=today, voter=me).exists()

    participantes = list(Participant.objects.filter(is_admin=False).order_by("name"))
    participantes = [p for p in participantes if p.id != me.id] 
    prev = {v.target_id: v.score for v in Vote.objects.filter(day=today, voter=me)}
    ya_enviado = envio_hecho

    return render(request, "votos/hoy.html", {
        "me": me,
        "participantes": participantes,
        "prev": prev,
        "today": today,
        "ya_enviado": ya_enviado,
        "envio_hecho": envio_hecho,
    })


def enviar_votacion(request):
    me = _get_me(request)
    if not me:
        return redirect("login")
    if request.method != "POST":
        return redirect("hoy")

    if me.is_admin:
        messages.error(request, "El administrador no puede enviar votaciones.")
        return redirect("admin_panel")

    today = timezone.localdate()

    if Submission.objects.filter(day=today, voter=me).exists():
        messages.error(request, "Ya enviaste tu votación de hoy. Pide al admin que te habilite para revotar si te has equivocado.")
        return redirect("hoy")

    participantes = [p for p in Participant.objects.filter(is_admin=False).order_by("name") if p.id != me.id]

    for p in participantes:
        val = request.POST.get(f"score_{p.id}", "").strip()
        if not val:
            continue
        score = int(val)
        if score < 1 or score > 10:
            messages.error(request, f"Puntuación inválida para {p.name}. Debe ser 1..10.")
            return redirect("hoy")
        Vote.objects.update_or_create(day=today, voter=me, target=p, defaults={"score": score})

    count_mios = Vote.objects.filter(day=today, voter=me).count()
    if count_mios == len(participantes):
        Submission.objects.get_or_create(day=today, voter=me)
        messages.success(request, "¡Votación enviada para hoy!")
    else:
        restantes = len(participantes) - count_mios
        messages.info(request, f"Te faltan {restantes} personas por puntuar.")

    return redirect("hoy")


def admin_panel(request):
    me = _get_me(request)
    if not me or not me.is_admin:
        return redirect("home")

    today = timezone.localdate()

    # Solo cuentan los no-admin como votantes necesarios
    votantes = list(Participant.objects.filter(is_admin=False).order_by("name"))
    total_participantes = len(votantes)

    enviados_ids = set(Submission.objects.filter(day=today).values_list("voter_id", flat=True))

    tabla = []
    for p in votantes:
        completo = p.id in enviados_ids
        tabla.append({
            "p": p,
            "completo": completo,
            "total_votos": Vote.objects.filter(day=today, voter=p).count(),
        })

    admin_votes_count = Vote.objects.filter(day=today, voter__is_admin=True).count()
    if admin_votes_count > 0:
        admin_user = Participant.objects.filter(is_admin=True).first()
        tabla.append({
            "p": admin_user,
            "completo": Submission.objects.filter(day=today, voter=admin_user).exists(),
            "total_votos": admin_votes_count,
        })

    todos_completos = (len(enviados_ids) == total_participantes)
    ya_revelado = Result.objects.filter(day=today).exists()

    return render(request, "votos/admin.html", {
        "me": me,
        "today": today,
        "total_participantes": total_participantes,
        "todos_completos": todos_completos,
        "ya_revelado": ya_revelado,
        "tabla": tabla,
        "completados": len(enviados_ids),
    })

@require_POST
def reset_votante(request, voter_id):
    me = _get_me(request)
    if not me or not me.is_admin:
        return redirect("home")

    today = timezone.localdate()
    voter = get_object_or_404(Participant, id=voter_id)

    Vote.objects.filter(day=today, voter=voter).delete()
    Submission.objects.filter(day=today, voter=voter).delete()

    messages.success(request, f"Se han borrado los votos de {voter.name} para hoy. Ya puede volver a votar (si no es admin).")
    return redirect("admin_panel")


def revelar(request):
    me = _get_me(request)
    if not me or not me.is_admin:
        return redirect("home")

    today = timezone.localdate()
    if Result.objects.filter(day=today).exists():
        messages.info(request, "Ya se reveló el resultado de hoy.")
        return redirect("admin_panel")

    total_participantes = Participant.objects.filter(is_admin=False).count()
    enviados = Submission.objects.filter(day=today, voter__is_admin=False).count()

    if enviados != total_participantes:
        messages.error(request, "Aún faltan votaciones (de participantes no-admin). No puedes revelar todavía.")
        return redirect("admin_panel")

    medias = (
        Vote.objects.filter(day=today, target__is_admin=False)
        .values("target")
        .annotate(avg=Avg("score"))
        .order_by("-avg")
    )
    if not medias:
        messages.error(request, "No hay votos válidos para hoy.")
        return redirect("admin_panel")

    medias = list(medias)
    mvp_target_id = medias[0]["target"]
    mvp_avg = float(medias[0]["avg"])
    flop_target_id = medias[-1]["target"]
    flop_avg = float(medias[-1]["avg"])

    res = Result.objects.create(
        day=today,
        revealed_by=me,
        mvp_id=mvp_target_id,
        mvp_avg=mvp_avg,
        flop_id=flop_target_id,
        flop_avg=flop_avg,
    )
    messages.success(request, f"Revelado: MVP {res.mvp.name} ({res.mvp_avg:.2f}) · Decepción {res.flop.name} ({res.flop_avg:.2f})")
    return redirect("historico")


def historico(request):
    me = _get_me(request)
    resultados = Result.objects.select_related("mvp", "flop", "revealed_by").order_by("-day")
    return render(request, "votos/historico.html", {"me": me, "resultados": resultados})
