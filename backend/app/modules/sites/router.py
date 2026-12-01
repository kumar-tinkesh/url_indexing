from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.permissions import Permission
from app.core.domains import InvalidDomain
from app.modules.sites import service
from app.modules.sites.models import Site
from app.modules.sites.schemas import SiteCreateIn, SiteOut, SitemapOut, SitemapSubmitIn
from app.modules.users.models import User

router = APIRouter(prefix="/sites", tags=["sites"])


def _own_site(site_id: int, user: User, db: Session) -> Site:
    site = service.get_site(db, user.id, site_id)
    if site is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Site not found")
    return site


@router.get("", response_model=list[SiteOut])
def list_sites(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_sites(db, user.id)


@router.post("", response_model=SiteOut, status_code=status.HTTP_201_CREATED)
def add_site(body: SiteCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        return service.create_site(db, user.id, body.domain)
    except InvalidDomain as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e)) from None
    except service.SiteExists as e:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{e} is already in your sites") from None
    except service.TooManySites as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Site limit reached ({e})") from None


@router.get("/{site_id}", response_model=SiteOut)
def get_site(site_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _own_site(site_id, user, db)


@router.delete("/{site_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_site(site_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    service.delete_site(db, _own_site(site_id, user, db))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{site_id}/verify/google", response_model=SiteOut)
def verify_google(site_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.verify_google(db, _own_site(site_id, user, db))


@router.post("/{site_id}/verify/indexnow", response_model=SiteOut)
def verify_indexnow(site_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.verify_indexnow(db, _own_site(site_id, user, db))


_sitemaps_user = require_permission(Permission.GSC_CONNECT)


@router.get("/{site_id}/sitemaps", response_model=list[SitemapOut])
def list_sitemaps(site_id: int, user: User = Depends(_sitemaps_user), db: Session = Depends(get_db)):
    try:
        return service.list_sitemaps(db, _own_site(site_id, user, db))
    except service.SitemapError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from None


@router.post("/{site_id}/sitemaps", response_model=list[SitemapOut])
def submit_sitemap(
    site_id: int,
    body: SitemapSubmitIn,
    user: User = Depends(_sitemaps_user),
    db: Session = Depends(get_db),
):
    """Submit a sitemap to Search Console. Returns the updated sitemap list."""
    site = _own_site(site_id, user, db)
    try:
        service.submit_sitemap(db, site, body.url)
        return service.list_sitemaps(db, site)
    except service.SitemapError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from None
