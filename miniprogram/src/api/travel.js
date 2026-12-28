import { request } from '../utils/request'

export function getTravelMap() {
  return request({ url: '/travel/map' })
}

export function listTrips() {
  return request({ url: '/travel/trips' })
}

export function getTrip(id) {
  return request({ url: `/travel/trips/${id}` })
}

export function createTrip(data) {
  return request({ url: '/travel/trips', method: 'POST', data })
}

export function updateTrip(id, data) {
  return request({ url: `/travel/trips/${id}`, method: 'PUT', data })
}

export function deleteTrip(id) {
  return request({ url: `/travel/trips/${id}`, method: 'DELETE' })
}

export function addTripPhoto(tripId, data) {
  return request({
    url: `/travel/trips/${tripId}/photos`,
    method: 'POST',
    data,
  })
}

export function deleteTripPhoto(id) {
  return request({ url: `/travel/photos/${id}`, method: 'DELETE' })
}

export function getUploadPolicy(filename) {
  return request({
    url: '/travel/upload-policy',
    method: 'POST',
    data: { filename },
  })
}

export function listWishlist() {
  return request({ url: '/travel/wishlist' })
}

export function createWish(data) {
  return request({ url: '/travel/wishlist', method: 'POST', data })
}

export function updateWish(id, data) {
  return request({ url: `/travel/wishlist/${id}`, method: 'PUT', data })
}

export function deleteWish(id) {
  return request({ url: `/travel/wishlist/${id}`, method: 'DELETE' })
}
